#!/usr/bin/env python3
"""
实时保存Gazebo LiDAR点云可视化图片
订阅LiDAR话题，将点云数据渲染为图片并保存
"""

import subprocess
import os
import time
import signal
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端，适合批量保存图片
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import re
from datetime import datetime

# 配置
LIDAR_TOPIC = "/lidar"
OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar_images"
SAVE_INTERVAL = 0.5  # 每0.5秒保存一次（对应2fps）
IMAGE_DPI = 150  # 图片分辨率

class LidarImageSaver:
    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        
        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"LiDAR可视化图片将保存到: {self.output_dir}")
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        print("\n停止保存LiDAR图片...")
        self.running = False
        sys.exit(0)
    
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
                return None
            
            angle_min = float(angle_min_match.group(1)) if angle_min_match else -1.396263
            angle_step = float(angle_step_match.group(1)) if angle_step_match else 0.00436
            vertical_angle_min = float(vertical_angle_min_match.group(1)) if vertical_angle_min_match else -0.2617994
            vertical_angle_step = float(vertical_angle_step_match.group(1)) if vertical_angle_step_match else 0.0349066
            vertical_count = int(vertical_count_match.group(1)) if vertical_count_match else 16
            horizontal_count = int(count_match.group(1)) if count_match else 640
            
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
        
        return np.array(points) if points else None
    
    def create_visualization(self, points, output_path, title="LiDAR Point Cloud"):
        """创建点云可视化图并保存"""
        if points is None or len(points) == 0:
            return False
        
        # 创建图形
        fig = plt.figure(figsize=(16, 12))
        
        distances = np.sqrt(np.sum(points**2, axis=1))
        
        # 3D视图
        ax1 = fig.add_subplot(2, 2, 1, projection='3d')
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
        plt.savefig(output_path, dpi=IMAGE_DPI, bbox_inches='tight')
        plt.close(fig)
        
        return True
    
    def save_lidar_image(self):
        """获取LiDAR数据并保存为可视化图片"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"lidar_image_{self.frame_count:06d}_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            # 使用gz topic -e -n 1 获取一次数据
            cmd = f"gz topic -e -t {LIDAR_TOPIC} -n 1"
            result = subprocess.run(
                cmd, 
                shell=True, 
                capture_output=True, 
                text=True,
                timeout=3
            )
            
            if result.returncode == 0 and result.stdout:
                # 解析点云数据
                points = self.parse_lidar_data(result.stdout)
                
                if points is not None and len(points) > 0:
                    # 创建可视化并保存
                    title = f"LiDAR Frame {self.frame_count}\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    if self.create_visualization(points, filepath, title):
                        self.frame_count += 1
                        print(f"✓ 已保存第 {self.frame_count} 帧图片: {filename} ({len(points)} points)")
                        return True
                    else:
                        print("警告: 创建可视化失败")
                        return False
                else:
                    print("警告: 解析出的点云为空")
                    return False
            else:
                print("警告: 未能获取LiDAR数据")
                return False
                
        except subprocess.TimeoutExpired:
            print("警告: 获取LiDAR数据超时")
            return False
        except Exception as e:
            print(f"错误: {e}")
            return False
    
    def run(self):
        """主循环：持续保存LiDAR可视化图片"""
        print(f"开始订阅话题: {LIDAR_TOPIC}")
        print(f"保存间隔: {SAVE_INTERVAL}秒")
        print(f"图片分辨率: {IMAGE_DPI} DPI")
        print("按 Ctrl+C 停止保存\n")
        
        while self.running:
            start_time = time.time()
            self.save_lidar_image()
            
            # 计算需要等待的时间
            elapsed = time.time() - start_time
            wait_time = max(0, SAVE_INTERVAL - elapsed)
            if wait_time > 0:
                time.sleep(wait_time)


class SingleViewLidarSaver:
    """只保存单一视角（俯视图）的简化版本，速度更快"""
    def __init__(self, view_type='top'):
        """
        view_type: 'top' (俯视图), 'side' (侧视图), 'front' (正视图), '3d' (3D视图)
        """
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        self.view_type = view_type
        
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"LiDAR {view_type} 视图图片将保存到: {self.output_dir}")
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        print("\n停止保存...")
        self.running = False
        sys.exit(0)
    
    def parse_lidar_data(self, data_str):
        """解析LiDAR数据"""
        points = []
        
        try:
            ranges = []
            for line in data_str.split('\n'):
                if line.startswith('ranges:'):
                    try:
                        range_val = float(line.split(':')[1].strip())
                        ranges.append(range_val)
                    except:
                        pass
            
            angle_min_match = re.search(r'angle_min:\s*([-\d.e+]+)', data_str)
            angle_step_match = re.search(r'angle_step:\s*([-\d.e+]+)', data_str)
            vertical_angle_min_match = re.search(r'vertical_angle_min:\s*([-\d.e+]+)', data_str)
            vertical_angle_step_match = re.search(r'vertical_angle_step:\s*([-\d.e+]+)', data_str)
            vertical_count_match = re.search(r'vertical_count:\s*(\d+)', data_str)
            count_match = re.search(r'count:\s*(\d+)', data_str)
            
            if not ranges:
                return None
            
            angle_min = float(angle_min_match.group(1)) if angle_min_match else -1.396263
            angle_step = float(angle_step_match.group(1)) if angle_step_match else 0.00436
            vertical_angle_min = float(vertical_angle_min_match.group(1)) if vertical_angle_min_match else -0.2617994
            vertical_angle_step = float(vertical_angle_step_match.group(1)) if vertical_angle_step_match else 0.0349066
            vertical_count = int(vertical_count_match.group(1)) if vertical_count_match else 16
            horizontal_count = int(count_match.group(1)) if count_match else 640
            
            idx = 0
            for v in range(vertical_count):
                vertical_angle = vertical_angle_min + v * vertical_angle_step
                for h in range(horizontal_count):
                    if idx >= len(ranges):
                        break
                    range_val = ranges[idx]
                    if 0.08 < range_val < 10.0:
                        horizontal_angle = angle_min + h * angle_step
                        x = range_val * np.cos(vertical_angle) * np.cos(horizontal_angle)
                        y = range_val * np.cos(vertical_angle) * np.sin(horizontal_angle)
                        z = range_val * np.sin(vertical_angle)
                        points.append([x, y, z])
                    idx += 1
        except Exception as e:
            print(f"解析错误: {e}")
        
        return np.array(points) if points else None
    
    def create_single_view(self, points, output_path, title="LiDAR"):
        """创建单一视角的可视化"""
        if points is None or len(points) == 0:
            return False
        
        distances = np.sqrt(np.sum(points**2, axis=1))
        
        if self.view_type == '3d':
            fig = plt.figure(figsize=(10, 8))
            ax = fig.add_subplot(111, projection='3d')
            scatter = ax.scatter(points[:, 0], points[:, 1], points[:, 2],
                                c=distances, cmap='jet', s=2, alpha=0.7)
            ax.set_xlabel('X (m)')
            ax.set_ylabel('Y (m)')
            ax.set_zlabel('Z (m)')
        else:
            fig, ax = plt.subplots(figsize=(10, 8))
            
            if self.view_type == 'top':
                scatter = ax.scatter(points[:, 0], points[:, 1],
                                    c=distances, cmap='jet', s=2, alpha=0.7)
                ax.set_xlabel('X (m)')
                ax.set_ylabel('Y (m)')
            elif self.view_type == 'side':
                scatter = ax.scatter(points[:, 0], points[:, 2],
                                    c=distances, cmap='jet', s=2, alpha=0.7)
                ax.set_xlabel('X (m)')
                ax.set_ylabel('Z (m)')
            elif self.view_type == 'front':
                scatter = ax.scatter(points[:, 1], points[:, 2],
                                    c=distances, cmap='jet', s=2, alpha=0.7)
                ax.set_xlabel('Y (m)')
                ax.set_ylabel('Z (m)')
            
            ax.grid(True, alpha=0.3)
            ax.axis('equal')
        
        ax.set_title(f'{title} ({len(points)} points)')
        plt.colorbar(scatter, label='Distance (m)')
        plt.tight_layout()
        plt.savefig(output_path, dpi=IMAGE_DPI, bbox_inches='tight')
        plt.close(fig)
        
        return True
    
    def save_frame(self):
        """保存一帧"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"lidar_{self.view_type}_{self.frame_count:06d}_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            cmd = f"gz topic -e -t {LIDAR_TOPIC} -n 1"
            result = subprocess.run(cmd, shell=True, capture_output=True, 
                                   text=True, timeout=3)
            
            if result.returncode == 0 and result.stdout:
                points = self.parse_lidar_data(result.stdout)
                
                if points is not None and len(points) > 0:
                    title = f"LiDAR {self.view_type.upper()} View - Frame {self.frame_count}"
                    if self.create_single_view(points, filepath, title):
                        self.frame_count += 1
                        print(f"✓ 第 {self.frame_count} 帧: {filename}")
                        return True
            return False
        except Exception as e:
            print(f"错误: {e}")
            return False
    
    def run(self):
        """主循环"""
        print(f"视图类型: {self.view_type}")
        print(f"保存间隔: {SAVE_INTERVAL}秒")
        print("按 Ctrl+C 停止\n")
        
        while self.running:
            start = time.time()
            self.save_frame()
            wait = max(0, SAVE_INTERVAL - (time.time() - start))
            if wait > 0:
                time.sleep(wait)


if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo LiDAR 可视化图片保存工具")
    print("=" * 60)
    
    # 检查gz命令是否可用
    try:
        subprocess.run(["gz", "topic", "-l"], capture_output=True, timeout=2)
    except FileNotFoundError:
        print("错误: 未找到 'gz' 命令，请确保Gazebo已正确安装")
        sys.exit(1)
    except Exception:
        pass
    
    print("\n选择保存模式:")
    print("1. 四视图模式（3D + 俯视 + 侧视 + 正视）")
    print("2. 仅俯视图（Top View）")
    print("3. 仅侧视图（Side View）")
    print("4. 仅正视图（Front View）")
    print("5. 仅3D视图")
    
    choice = input("\n请选择 (1/2/3/4/5) [默认1]: ").strip() or '1'
    
    if choice == '1':
        saver = LidarImageSaver()
    elif choice == '2':
        saver = SingleViewLidarSaver('top')
    elif choice == '3':
        saver = SingleViewLidarSaver('side')
    elif choice == '4':
        saver = SingleViewLidarSaver('front')
    elif choice == '5':
        saver = SingleViewLidarSaver('3d')
    else:
        saver = LidarImageSaver()
    
    saver.run()
