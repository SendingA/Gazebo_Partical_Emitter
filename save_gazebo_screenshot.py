#!/usr/bin/env python3
"""
自动截取Gazebo中LiDAR可视化窗口的截图
需要安装: sudo apt install scrot 或 gnome-screenshot
"""

import subprocess
import os
import time
import signal
import sys
from datetime import datetime

# 配置
OUTPUT_DIR = "/home/liushe10/gazebo_images/lidar_screenshots"
SAVE_INTERVAL = 0.5  # 秒
WINDOW_TITLE = "Gazebo"  # Gazebo窗口标题

class GazeboScreenshotSaver:
    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"截图将保存到: {self.output_dir}")
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # 检测可用的截图工具
        self.screenshot_tool = self._detect_screenshot_tool()
        if not self.screenshot_tool:
            print("错误: 未找到可用的截图工具")
            print("请安装: sudo apt install scrot 或 gnome-screenshot 或 import (imagemagick)")
            sys.exit(1)
    
    def _detect_screenshot_tool(self):
        """检测可用的截图工具"""
        tools = ['scrot', 'gnome-screenshot', 'import']
        for tool in tools:
            try:
                subprocess.run(['which', tool], capture_output=True, check=True)
                print(f"使用截图工具: {tool}")
                return tool
            except:
                pass
        return None
    
    def signal_handler(self, sig, frame):
        print("\n停止截图...")
        self.running = False
        sys.exit(0)
    
    def get_window_id(self, window_name):
        """获取窗口ID"""
        try:
            # 使用 xdotool 查找窗口
            result = subprocess.run(
                ['xdotool', 'search', '--name', window_name],
                capture_output=True, text=True
            )
            if result.stdout.strip():
                window_ids = result.stdout.strip().split('\n')
                return window_ids[0]  # 返回第一个匹配的窗口
        except FileNotFoundError:
            print("警告: xdotool 未安装，将截取整个屏幕")
            print("安装: sudo apt install xdotool")
        except Exception as e:
            print(f"获取窗口ID失败: {e}")
        return None
    
    def take_screenshot(self, filename):
        """截取截图"""
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            if self.screenshot_tool == 'scrot':
                # scrot 可以截取指定窗口
                window_id = self.get_window_id(WINDOW_TITLE)
                if window_id:
                    # 截取指定窗口
                    cmd = ['scrot', '-u', filepath]  # -u 截取当前聚焦窗口
                else:
                    cmd = ['scrot', filepath]
                    
            elif self.screenshot_tool == 'gnome-screenshot':
                window_id = self.get_window_id(WINDOW_TITLE)
                if window_id:
                    cmd = ['gnome-screenshot', '-w', '-f', filepath]  # -w 截取当前窗口
                else:
                    cmd = ['gnome-screenshot', '-f', filepath]
                    
            elif self.screenshot_tool == 'import':
                # ImageMagick 的 import 命令
                window_id = self.get_window_id(WINDOW_TITLE)
                if window_id:
                    cmd = ['import', '-window', window_id, filepath]
                else:
                    cmd = ['import', '-window', 'root', filepath]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            
            if os.path.exists(filepath):
                return True
            return False
            
        except Exception as e:
            print(f"截图失败: {e}")
            return False
    
    def run(self):
        """主循环"""
        print(f"保存间隔: {SAVE_INTERVAL}秒")
        print("按 Ctrl+C 停止\n")
        print("提示: 请确保Gazebo窗口可见且LiDAR可视化已开启")
        
        while self.running:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"gazebo_lidar_{self.frame_count:06d}_{timestamp}.png"
            
            start = time.time()
            if self.take_screenshot(filename):
                self.frame_count += 1
                print(f"✓ 第 {self.frame_count} 帧: {filename}")
            else:
                print("截图失败，重试...")
            
            elapsed = time.time() - start
            wait = max(0, SAVE_INTERVAL - elapsed)
            if wait > 0:
                time.sleep(wait)


class GazeboServiceScreenshot:
    """使用Gazebo服务截图（更可靠）"""
    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.running = True
        self.frame_count = 0
        
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"截图将保存到: {self.output_dir}")
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        print("\n停止...")
        self.running = False
        sys.exit(0)
    
    def take_screenshot_via_service(self):
        """使用Gazebo服务截图"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"gz_screenshot_{self.frame_count:06d}_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            # 使用 gz service 调用截图服务
            # 服务名称可能是 /gui/screenshot 或类似
            cmd = f'gz service -s /gui/screenshot --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 2000 --req \'data: "{filepath}"\''
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
            
            # 等待文件生成
            time.sleep(0.2)
            
            if os.path.exists(filepath):
                self.frame_count += 1
                print(f"✓ 第 {self.frame_count} 帧: {filename}")
                return True
            else:
                return False
                
        except Exception as e:
            print(f"服务调用失败: {e}")
            return False
    
    def run(self):
        """主循环"""
        print(f"保存间隔: {SAVE_INTERVAL}秒")
        print("使用Gazebo服务截图")
        print("按 Ctrl+C 停止\n")
        
        while self.running:
            start = time.time()
            self.take_screenshot_via_service()
            
            elapsed = time.time() - start
            wait = max(0, SAVE_INTERVAL - elapsed)
            if wait > 0:
                time.sleep(wait)


if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo 截图工具")
    print("=" * 60)
    
    print("\n选择模式:")
    print("1. 使用系统截图工具 (scrot/gnome-screenshot)")
    print("2. 使用Gazebo服务截图 (更可靠)")
    
    choice = input("\n请选择 (1/2) [默认1]: ").strip() or '1'
    
    if choice == '2':
        saver = GazeboServiceScreenshot()
    else:
        saver = GazeboScreenshotSaver()
    
    saver.run()
