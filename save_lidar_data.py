#!/usr/bin/env python3
"""
自动订阅Gazebo LiDAR话题并保存点云数据
使用方法：在运行Gazebo仿真的同时，在另一个终端运行此脚本
"""

import subprocess
import os
import time
import signal
import sys
from datetime import datetime

# 配置
LIDAR_TOPIC = "/lidar"
OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar"
SAVE_INTERVAL = 0.5  # 每0.5秒保存一次（对应2fps）

class LidarSaver:
    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        
        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"LiDAR数据将保存到: {self.output_dir}")
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        print("\n停止保存LiDAR数据...")
        self.running = False
        sys.exit(0)
    
    def save_lidar_frame(self):
        """保存单帧LiDAR数据"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"lidar_frame_{self.frame_count:06d}_{timestamp}.txt"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            # 使用gz topic -e -n 1 获取一次数据
            cmd = f"gz topic -e -t {LIDAR_TOPIC} -n 1"
            result = subprocess.run(
                cmd, 
                shell=True, 
                capture_output=True, 
                text=True,
                timeout=2
            )
            
            if result.returncode == 0 and result.stdout:
                with open(filepath, 'w') as f:
                    f.write(result.stdout)
                self.frame_count += 1
                print(f"已保存第 {self.frame_count} 帧: {filename}")
                return True
            else:
                print(f"警告: 未能获取LiDAR数据")
                return False
                
        except subprocess.TimeoutExpired:
            print("警告: 获取LiDAR数据超时")
            return False
        except Exception as e:
            print(f"错误: {e}")
            return False
    
    def run(self):
        """主循环：持续保存LiDAR数据"""
        print(f"开始订阅话题: {LIDAR_TOPIC}")
        print(f"保存间隔: {SAVE_INTERVAL}秒")
        print("按 Ctrl+C 停止保存\n")
        
        while self.running:
            self.save_lidar_frame()
            time.sleep(SAVE_INTERVAL)

if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo LiDAR数据保存工具")
    print("=" * 60)
    
    # 检查gz命令是否可用
    try:
        subprocess.run(["gz", "topic", "-l"], capture_output=True, timeout=2)
    except FileNotFoundError:
        print("错误: 未找到 'gz' 命令，请确保Gazebo已正确安装")
        sys.exit(1)
    except Exception:
        pass
    
    saver = LidarSaver()
    saver.run()
