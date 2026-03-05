#!/usr/bin/env python3
"""
可视化Gazebo LiDAR点云数据并生成图片
支持实时订阅或读取已保存的文件
"""

import subprocess
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import re
from datetime import datetime

# 配置
LIDAR_TOPIC = "/lidar"
OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar"
VIS_OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar_visualizations"

class LidarVisualizer:
    def __init__(self):
        self.vis_output_dir = VIS_OUTPUT_DIR
        os.makedirs(self.vis_output_dir, exist_ok=True)
        print(f"可视化图片将保存到: {self.vis_output_dir}")
    
    def parse_lidar_data(self, data_str):
        """解析LiDAR数据文本，提取点云坐标"""
        points = []
        
        try:
            # 查找所有ranges值（每行一个）
            ranges = []
            for line in data_str.split('\n'):
                if line.startswith('ranges:'):
                    try:
                        range_val = float(line.split(':')[1].strip())
                        ranges.append(range_val)
                    except:
                        pass
            
            # 查找角度信息
            angle_min_match = re.search(r'angle_min:\s*([-\d.e+]+)', data_str)
            angle_step_match = re.search(r'angle_step:\s*([-\d.e+]+)', data_str)
            vertical_angle_min_match = re.search(r'vertical_angle_min:\s*([-\d.e+]+)', data_str)
            vertical_angle_step_match = re.search(r'vertical_angle_step:\s*([-\d.e+]+)', data_str)
            vertical_count_match = re.search(r'vertical_count:\s*(\d+)', data_str)
            count_match = re.search(r'count:\s*(\d+)', data_str)
            
            if not ranges:
                print("警告: 未找到ranges数据")
                return None
            
            angle_min = float(angle_min_match.group(1)) if angle_min_match else -1.396263
            angle_step = float(angle_step_match.group(1)) if angle_step_match else 0.00436
            vertical_angle_min = float(vertical_angle_min_match.group(1)) if vertical_angle_min_match else -0.2617994
            vertical_angle_step = float(vertical_angle_step_match.group(1)) if vertical_angle_step_match else 0.0349066
            vertical_count = int(vertical_count_match.group(1)) if vertical_count_match else 16
            horizontal_count = int(count_match.group(1)) if count_match else 640
            
            print(f"解析参数: {len(ranges)} ranges, {vertical_count} 垂直线, {horizontal_count} 水平点")
            
            # 转换为3D点云
            idx = 0
            for v in range(vertical_count):
                vertical_angle = vertical_angle_min + v * vertical_angle_step
                for h in range(horizontal_count):
                    if idx >= len(ranges):
                        break
                    range_val = ranges[idx]
                    if 0.08 < range_val < 10.0:  # 有效范围
                        horizontal_angle = angle_min + h * angle_step
                        
                        # 球坐标转笛卡尔坐标
                        x = range_val * np.cos(vertical_angle) * np.cos(horizontal_angle)
                        y = range_val * np.cos(vertical_angle) * np.sin(horizontal_angle)
                        z = range_val * np.sin(vertical_angle)
                        points.append([x, y, z])
                    idx += 1
        
        except Exception as e:
            print(f"解析数据时出错: {e}")
            import traceback
            traceback.print_exc()
        
        return np.array(points) if points else None
    
    def visualize_pointcloud(self, points, output_filename=None, title="LiDAR Point Cloud"):
        """可视化点云并保存为图片"""
        if points is None or len(points) == 0:
            print("错误: 没有有效的点云数据")
            return None
        
        # 创建3D图形
        fig = plt.figure(figsize=(15, 10))
        
        # 3D视图
        ax1 = fig.add_subplot(2, 2, 1, projection='3d')
        distances = np.sqrt(np.sum(points**2, axis=1))
        scatter1 = ax1.scatter(points[:, 0], points[:, 1], points[:, 2], 
                              c=distances, cmap='jet', s=1, alpha=0.6)
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.set_zlabel('Z (m)')
        ax1.set_title(f'{title}\n3D View ({len(points)} points)')
        plt.colorbar(scatter1, ax=ax1, label='Distance (m)', shrink=0.5)
        
        # 俯视图 (XY平面)
        ax2 = fig.add_subplot(2, 2, 2)
        scatter2 = ax2.scatter(points[:, 0], points[:, 1], 
                              c=distances, cmap='jet', s=1, alpha=0.6)
        ax2.set_xlabel('X (m)')
        ax2.set_ylabel('Y (m)')
        ax2.set_title('Top View (XY Plane)')
        ax2.grid(True, alpha=0.3)
        ax2.axis('equal')
        plt.colorbar(scatter2, ax=ax2, label='Distance (m)')
        
        # 侧视图 (XZ平面)
        ax3 = fig.add_subplot(2, 2, 3)
        scatter3 = ax3.scatter(points[:, 0], points[:, 2], 
                              c=distances, cmap='jet', s=1, alpha=0.6)
        ax3.set_xlabel('X (m)')
        ax3.set_ylabel('Z (m)')
        ax3.set_title('Side View (XZ Plane)')
        ax3.grid(True, alpha=0.3)
        ax3.axis('equal')
        plt.colorbar(scatter3, ax=ax3, label='Distance (m)')
        
        # 正视图 (YZ平面)
        ax4 = fig.add_subplot(2, 2, 4)
        scatter4 = ax4.scatter(points[:, 1], points[:, 2], 
                              c=distances, cmap='jet', s=1, alpha=0.6)
        ax4.set_xlabel('Y (m)')
        ax4.set_ylabel('Z (m)')
        ax4.set_title('Front View (YZ Plane)')
        ax4.grid(True, alpha=0.3)
        ax4.axis('equal')
        plt.colorbar(scatter4, ax=ax4, label='Distance (m)')
        
        plt.tight_layout()
        
        # 保存图片
        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"lidar_visualization_{timestamp}.png"
        
        output_path = os.path.join(self.vis_output_dir, output_filename)
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"✓ 可视化图片已保存: {output_path}")
        
        plt.close()
        return output_path
    
    def visualize_from_topic(self):
        """从话题实时获取并可视化"""
        print(f"正在订阅话题: {LIDAR_TOPIC}")
        
        try:
            cmd = f"gz topic -e -t {LIDAR_TOPIC} -n 1"
            result = subprocess.run(
                cmd, 
                shell=True, 
                capture_output=True, 
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                print("✓ 成功获取LiDAR数据")
                points = self.parse_lidar_data(result.stdout)
                
                if points is not None and len(points) > 0:
                    self.visualize_pointcloud(points, title="Real-time LiDAR Data")
                else:
                    print("警告: 解析出的点云为空")
            else:
                print("错误: 无法获取LiDAR数据")
                print("请确保Gazebo仿真正在运行")
                
        except subprocess.TimeoutExpired:
            print("错误: 获取数据超时，请确保Gazebo正在运行")
        except Exception as e:
            print(f"错误: {e}")
    
    def visualize_from_file(self, filepath):
        """从文件读取并可视化"""
        if not os.path.exists(filepath):
            print(f"错误: 文件不存在: {filepath}")
            return
        
        print(f"正在读取文件: {filepath}")
        with open(filepath, 'r') as f:
            data_str = f.read()
        
        points = self.parse_lidar_data(data_str)
        
        if points is not None and len(points) > 0:
            filename = os.path.basename(filepath).replace('.txt', '.png')
            self.visualize_pointcloud(points, output_filename=filename,
                                     title=f"LiDAR Data from {os.path.basename(filepath)}")
        else:
            print("警告: 解析出的点云为空")
    
    def visualize_latest_file(self):
        """可视化最新保存的LiDAR文件"""
        if not os.path.exists(OUTPUT_DIR):
            print(f"错误: 目录不存在: {OUTPUT_DIR}")
            return
        
        files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.txt')]
        if not files:
            print(f"错误: 在 {OUTPUT_DIR} 中没有找到LiDAR数据文件")
            return
        
        latest_file = max([os.path.join(OUTPUT_DIR, f) for f in files], 
                         key=os.path.getmtime)
        self.visualize_from_file(latest_file)

if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo LiDAR数据可视化工具")
    print("=" * 60)
    
    visualizer = LidarVisualizer()
    
    if len(sys.argv) > 1:
        # 命令行指定文件
        filepath = sys.argv[1]
        visualizer.visualize_from_file(filepath)
    else:
        # 先尝试从话题获取实时数据
        print("\n选择模式:")
        print("1. 从话题实时获取并可视化")
        print("2. 可视化最新保存的文件")
        print("3. 指定文件路径可视化")
        
        choice = input("\n请选择 (1/2/3): ").strip()
        
        if choice == '1':
            visualizer.visualize_from_topic()
        elif choice == '2':
            visualizer.visualize_latest_file()
        elif choice == '3':
            filepath = input("请输入文件路径: ").strip()
            visualizer.visualize_from_file(filepath)
        else:
            print("默认使用实时模式...")
            visualizer.visualize_from_topic()
    
    print("\n完成！")
