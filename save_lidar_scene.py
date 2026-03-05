#!/usr/bin/env python3
"""
使用Gazebo GUI服务保存3D场景截图（包含LiDAR可视化）
这会保存Gazebo主3D视图的画面，包括VisualizeLidar渲染的点云

使用方法:
1. 启动Gazebo仿真
2. 确保LiDAR可视化已启用（在3D场景中可见点云）
3. 运行此脚本
"""

import subprocess
import os
import time
import signal
import sys
from datetime import datetime

# 配置
OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar_scene_screenshots"
SAVE_INTERVAL = 0.5  # 秒
SERVICE_NAME = "/gui/screenshot"

class GazeboSceneCapture:
    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"截图将保存到: {self.output_dir}")
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        print("\n停止截图...")
        self.running = False
        sys.exit(0)
    
    def take_screenshot(self):
        """使用Gazebo /gui/screenshot 服务截图"""
        # 获取截图前的文件列表
        existing_files = set(os.listdir(self.output_dir)) if os.path.exists(self.output_dir) else set()
        
        try:
            # 调用 Gazebo 截图服务
            # 只提供目录路径，让Gazebo自动生成带时间戳的文件名
            cmd = [
                'gz', 'service', '-s', SERVICE_NAME,
                '--reqtype', 'gz.msgs.StringMsg',
                '--reptype', 'gz.msgs.Boolean',
                '--timeout', '2000',
                '--req', f'data: "{self.output_dir}"'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            # 等待文件写入
            time.sleep(0.2)
            
            # 检查是否有新文件生成
            current_files = set(os.listdir(self.output_dir))
            new_files = current_files - existing_files
            
            if new_files:
                self.frame_count += 1
                new_file = list(new_files)[0]
                filepath = os.path.join(self.output_dir, new_file)
                file_size = os.path.getsize(filepath) / 1024  # KB
                print(f"✓ 第 {self.frame_count} 帧: {new_file} ({file_size:.1f} KB)")
                return True
            else:
                if result.stderr:
                    print(f"警告: {result.stderr.strip()}")
                print("警告: 未检测到新文件")
                return False
                
        except subprocess.TimeoutExpired:
            print("警告: 截图服务超时")
            return False
        except Exception as e:
            print(f"错误: {e}")
            return False
    
    def check_service(self):
        """检查截图服务是否可用"""
        try:
            result = subprocess.run(
                ['gz', 'service', '-l'],
                capture_output=True, text=True, timeout=3
            )
            if SERVICE_NAME in result.stdout:
                print(f"✓ 截图服务可用: {SERVICE_NAME}")
                return True
            else:
                print(f"错误: 截图服务不可用")
                print("请确保Gazebo GUI正在运行")
                return False
        except Exception as e:
            print(f"错误: 无法检查服务 - {e}")
            return False
    
    def run(self):
        """主循环：持续截图"""
        if not self.check_service():
            sys.exit(1)
        
        print(f"\n保存间隔: {SAVE_INTERVAL}秒")
        print("按 Ctrl+C 停止截图\n")
        print("=" * 50)
        
        while self.running:
            start = time.time()
            self.take_screenshot()
            
            elapsed = time.time() - start
            wait = max(0, SAVE_INTERVAL - elapsed)
            if wait > 0:
                time.sleep(wait)


def single_screenshot():
    """单次截图"""
    output_dir = OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)
    
    # 获取截图前的文件列表
    existing_files = set(os.listdir(output_dir)) if os.path.exists(output_dir) else set()
    
    print(f"正在截图...")
    
    cmd = [
        'gz', 'service', '-s', SERVICE_NAME,
        '--reqtype', 'gz.msgs.StringMsg',
        '--reptype', 'gz.msgs.Boolean',
        '--timeout', '3000',
        '--req', f'data: "{output_dir}"'
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        time.sleep(0.3)
        
        # 检查新生成的文件
        current_files = set(os.listdir(output_dir))
        new_files = current_files - existing_files
        
        if new_files:
            new_file = list(new_files)[0]
            filepath = os.path.join(output_dir, new_file)
            print(f"✓ 截图已保存: {filepath}")
        else:
            print("截图失败: 未检测到新文件")
            if result.stderr:
                print(f"错误: {result.stderr}")
    except Exception as e:
        print(f"错误: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo 3D场景截图工具 (包含LiDAR可视化)")
    print("=" * 60)
    
    # 检查gz命令
    try:
        subprocess.run(['gz', 'service', '-l'], capture_output=True, timeout=2)
    except FileNotFoundError:
        print("错误: 未找到 'gz' 命令")
        sys.exit(1)
    except:
        pass
    
    print("\n选择模式:")
    print("1. 连续截图模式 (自动定时截图)")
    print("2. 单次截图")
    
    choice = input("\n请选择 (1/2) [默认1]: ").strip() or '1'
    
    if choice == '2':
        single_screenshot()
    else:
        # 可以调整截图间隔
        interval = input(f"截图间隔(秒) [默认{SAVE_INTERVAL}]: ").strip()
        if interval:
            try:
                SAVE_INTERVAL = float(interval)
            except:
                pass
        
        capturer = GazeboSceneCapture()
        capturer.run()
