#!/usr/bin/env python3
"""
将Gazebo传感器保存的图片序列转换为视频
支持RGB相机、深度相机、热成像相机、LiDAR场景截图等
支持自动同步各传感器视频时长
"""

import os
import re
import subprocess
import sys
import shutil
from datetime import datetime

# 配置
BASE_DIR = "/home/liushe10/gazebo_images"
OUTPUT_DIR = "/home/liushe10/gazebo_images/videos"
DEFAULT_FPS = 10  # 默认视频帧率
TARGET_DURATION = 30  # 目标视频时长（秒），用于同步模式

# 传感器目录配置（包含SDF中定义的原始帧率）
# 调整帧率使视频时长约150秒
SENSOR_DIRS = {
    'rgb': {
        'dir': 'rgb',
        'pattern': r'camera_with_lidar::link::camera_(\d+)\.png',
        'description': 'RGB相机',
        'native_fps': 17  # 2602帧 / 150秒 ≈ 17 fps
    },
    'depth': {
        'dir': 'depth', 
        'pattern': r'camera_with_lidar::link::depth_camera1_(\d+)\.png',
        'description': '深度相机',
        'native_fps': 7  # 1041帧 / 150秒 ≈ 7 fps
    },
    'thermal': {
        'dir': 'thermal',
        'pattern': r'thermal_camera::link::thermal_camera_(\d+)\.png',
        'description': '热成像相机',
        'native_fps': 17  # 2602帧 / 150秒 ≈ 17 fps
    },
    'lidar_scene': {
        'dir': 'lidar_scene_screenshots',
        'pattern': r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+)\.png',
        'description': 'LiDAR场景截图',
        'native_fps': 18  # 92帧 / 5秒 ≈ 18 fps
    },
    'lidar_images': {
        'dir': 'lidar_images',
        'pattern': r'lidar_.*_(\d+)_.*\.png',
        'description': 'LiDAR可视化图像',
        'native_fps': 23  # 117帧 / 5秒 ≈ 23 fps
    }
}

def check_ffmpeg():
    """检查ffmpeg是否安装"""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        print("错误: 未找到 ffmpeg")
        print("请安装: sudo apt install ffmpeg")
        return False


def get_sorted_images(input_dir, pattern):
    """获取排序后的图像文件列表"""
    if not os.path.exists(input_dir):
        return []
    
    files = os.listdir(input_dir)
    image_files = []
    
    for f in files:
        if not f.endswith('.png'):
            continue
        match = re.match(pattern, f)
        if match:
            # 提取排序键
            sort_key = match.group(1)
            try:
                # 尝试转换为数字排序
                sort_key = int(sort_key)
            except ValueError:
                # 保持字符串排序（用于时间戳格式）
                pass
            image_files.append((sort_key, f))
    
    # 排序
    image_files.sort(key=lambda x: x[0])
    return [f for _, f in image_files]


def create_symlinks_for_ffmpeg(input_dir, image_files, temp_dir):
    """创建符号链接，避免文件名特殊字符问题"""
    os.makedirs(temp_dir, exist_ok=True)
    
    for i, img in enumerate(image_files):
        src = os.path.join(input_dir, img)
        dst = os.path.join(temp_dir, f"frame_{i:06d}.png")
        
        # 创建符号链接
        if os.path.exists(dst):
            os.remove(dst)
        os.symlink(src, dst)
    
    return temp_dir


def create_video_ffmpeg(input_dir, image_files, output_path, fps):
    """使用ffmpeg创建视频"""
    if not image_files:
        print("  没有图像文件")
        return False
    
    # 创建临时目录存放符号链接（避免特殊字符问题）
    temp_dir = os.path.join(input_dir, '_temp_frames')
    
    try:
        # 创建符号链接
        create_symlinks_for_ffmpeg(input_dir, image_files, temp_dir)
        
        # 使用ffmpeg的图像序列模式
        input_pattern = os.path.join(temp_dir, 'frame_%06d.png')
        
        # 使用 libopenh264 编码器（更兼容）
        cmd = [
            'ffmpeg', '-y',
            '-framerate', str(fps),
            '-i', input_pattern,
            '-c:v', 'libopenh264',
            '-pix_fmt', 'yuv420p',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0 and os.path.exists(output_path):
            file_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
            duration = len(image_files) / fps
            print(f"  ✓ 视频已保存: {output_path}")
            print(f"    大小: {file_size:.2f} MB, 时长: {duration:.1f}秒, 帧率: {fps} fps")
            return True
        else:
            # 打印更详细的错误信息
            if result.stderr:
                # 只打印错误的关键部分
                error_lines = result.stderr.split('\n')
                for line in error_lines:
                    if 'error' in line.lower() or 'Error' in line:
                        print(f"  错误: {line}")
                        break
                else:
                    print(f"  错误: ffmpeg 返回码 {result.returncode}")
            return False
            
    finally:
        # 清理临时目录
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)


def create_video_from_images(input_dir, pattern, output_path, fps):
    """从图像序列创建视频（使用图像模式匹配方式）"""
    if not os.path.exists(input_dir):
        print(f"  目录不存在: {input_dir}")
        return False
    
    image_files = get_sorted_images(input_dir, pattern)
    
    if not image_files:
        print("  没有匹配的图像文件")
        return False
    
    print(f"  找到 {len(image_files)} 张图像")
    
    return create_video_ffmpeg(input_dir, image_files, output_path, fps)


def calculate_sync_fps(target_duration=TARGET_DURATION):
    """计算各传感器的帧率，使视频时长同步"""
    print(f"\n计算同步帧率 (目标时长: {target_duration}秒)...")
    print("-" * 60)
    
    fps_dict = {}
    image_counts = {}
    
    for sensor_name, config in SENSOR_DIRS.items():
        input_dir = os.path.join(BASE_DIR, config['dir'])
        if os.path.exists(input_dir):
            image_files = get_sorted_images(input_dir, config['pattern'])
            count = len(image_files)
            image_counts[sensor_name] = count
            
            if count > 0:
                # 计算帧率: fps = 帧数 / 目标时长
                fps = max(1, round(count / target_duration))
                fps_dict[sensor_name] = fps
                actual_duration = count / fps
                print(f"  {config['description']:15}: {count:5} 帧 -> {fps:3} fps -> {actual_duration:.1f}秒")
            else:
                fps_dict[sensor_name] = DEFAULT_FPS
        else:
            fps_dict[sensor_name] = DEFAULT_FPS
            image_counts[sensor_name] = 0
    
    print("-" * 60)
    return fps_dict, image_counts


def calculate_native_fps_with_lidar_sync():
    """使用SDF原始帧率，并根据相机视频时长同步计算LiDAR帧率"""
    print("\n使用SDF原始帧率，并同步LiDAR...")
    print("-" * 60)
    
    fps_dict = {}
    image_counts = {}
    reference_duration = None
    
    # 首先处理有原始帧率的传感器
    for sensor_name, config in SENSOR_DIRS.items():
        input_dir = os.path.join(BASE_DIR, config['dir'])
        if os.path.exists(input_dir):
            image_files = get_sorted_images(input_dir, config['pattern'])
            count = len(image_files)
            image_counts[sensor_name] = count
            
            if count > 0 and config.get('native_fps'):
                # 使用SDF中定义的原始帧率
                fps = config['native_fps']
                fps_dict[sensor_name] = fps
                duration = count / fps
                
                # 使用RGB相机作为参考时长
                if sensor_name == 'rgb':
                    reference_duration = duration
                
                print(f"  {config['description']:15}: {count:5} 帧 @ {fps:3} fps (原始) -> {duration:.1f}秒")
        else:
            image_counts[sensor_name] = 0
    
    # 然后处理LiDAR传感器，根据参考时长计算帧率
    if reference_duration:
        print(f"\n  参考时长 (RGB相机): {reference_duration:.1f}秒")
        print()
        
        for sensor_name, config in SENSOR_DIRS.items():
            if config.get('native_fps') is None:  # LiDAR类传感器
                input_dir = os.path.join(BASE_DIR, config['dir'])
                if os.path.exists(input_dir):
                    image_files = get_sorted_images(input_dir, config['pattern'])
                    count = len(image_files)
                    image_counts[sensor_name] = count
                    
                    if count > 0:
                        # 根据参考时长计算帧率
                        fps = max(1, round(count / reference_duration))
                        fps_dict[sensor_name] = fps
                        actual_duration = count / fps
                        print(f"  {config['description']:15}: {count:5} 帧 @ {fps:3} fps (计算) -> {actual_duration:.1f}秒")
                    else:
                        fps_dict[sensor_name] = DEFAULT_FPS
                else:
                    fps_dict[sensor_name] = DEFAULT_FPS
                    image_counts[sensor_name] = 0
    
    print("-" * 60)
    return fps_dict, image_counts


def convert_all_sensors(fps=None, sync_mode=False):
    """转换所有传感器的图像为视频"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 如果是同步模式，计算各传感器的帧率
    if sync_mode:
        fps_dict, _ = calculate_sync_fps()
    else:
        fps_dict = {name: (fps or DEFAULT_FPS) for name in SENSOR_DIRS}
    
    results = {}
    
    for sensor_name, config in SENSOR_DIRS.items():
        input_dir = os.path.join(BASE_DIR, config['dir'])
        output_file = f"{sensor_name}_{timestamp}.mp4"
        output_path = os.path.join(OUTPUT_DIR, output_file)
        
        sensor_fps = fps_dict.get(sensor_name, DEFAULT_FPS)
        
        print(f"\n处理 {config['description']} ({sensor_name})...")
        print(f"  输入目录: {input_dir}")
        print(f"  帧率: {sensor_fps} fps")
        
        success = create_video_from_images(
            input_dir, 
            config['pattern'], 
            output_path,
            sensor_fps
        )
        
        results[sensor_name] = success
    
    return results


def convert_single_sensor(sensor_name, fps=DEFAULT_FPS):
    """转换单个传感器的图像为视频"""
    if sensor_name not in SENSOR_DIRS:
        print(f"错误: 未知的传感器类型 '{sensor_name}'")
        print(f"可用的传感器: {', '.join(SENSOR_DIRS.keys())}")
        return False
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    config = SENSOR_DIRS[sensor_name]
    input_dir = os.path.join(BASE_DIR, config['dir'])
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"{sensor_name}_{timestamp}.mp4"
    output_path = os.path.join(OUTPUT_DIR, output_file)
    
    print(f"\n处理 {config['description']} ({sensor_name})...")
    print(f"  输入目录: {input_dir}")
    
    return create_video_from_images(input_dir, config['pattern'], output_path, fps)


def list_available_images():
    """列出各传感器目录中的图像数量"""
    print("\n可用的图像数据:")
    print("-" * 60)
    
    for sensor_name, config in SENSOR_DIRS.items():
        input_dir = os.path.join(BASE_DIR, config['dir'])
        if os.path.exists(input_dir):
            image_files = get_sorted_images(input_dir, config['pattern'])
            count = len(image_files)
            status = f"{count} 张图像" if count > 0 else "无图像"
        else:
            status = "目录不存在"
        
        print(f"  {config['description']:15} ({sensor_name:15}): {status}")
    
    print("-" * 60)


if __name__ == "__main__":
    print("=" * 60)
    print("Gazebo 传感器图像转视频工具")
    print("=" * 60)
    
    if not check_ffmpeg():
        sys.exit(1)
    
    # 显示可用图像
    list_available_images()
    
    print("\n选择操作:")
    print("1. 原始帧率模式 - RGB/深度/热成像使用SDF帧率，LiDAR同步 (推荐)")
    print("2. 同步模式 - 自动调整所有帧率使视频时长相同")
    print("3. 统一帧率模式 - 所有传感器使用相同帧率")
    print("4. 转换单个传感器")
    
    choice = input("\n请选择 (1/2/3/4) [默认1]: ").strip() or '1'
    
    if choice == '1':
        # 原始帧率模式
        fps_dict, _ = calculate_native_fps_with_lidar_sync()
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for sensor_name, config in SENSOR_DIRS.items():
            input_dir = os.path.join(BASE_DIR, config['dir'])
            output_file = f"{sensor_name}_{timestamp}.mp4"
            output_path = os.path.join(OUTPUT_DIR, output_file)
            
            sensor_fps = fps_dict.get(sensor_name, DEFAULT_FPS)
            
            print(f"\n处理 {config['description']} ({sensor_name})...")
            print(f"  输入目录: {input_dir}")
            print(f"  帧率: {sensor_fps} fps")
            
            create_video_from_images(input_dir, config['pattern'], output_path, sensor_fps)
        
    elif choice == '2':
        # 同步模式
        duration = input(f"目标视频时长(秒) [默认{TARGET_DURATION}]: ").strip()
        if duration:
            try:
                TARGET_DURATION = float(duration)
            except:
                pass
        
        results = convert_all_sensors(sync_mode=True)
        
    elif choice == '3':
        # 统一帧率模式
        fps_input = input(f"请输入帧率 [默认{DEFAULT_FPS}]: ").strip()
        try:
            fps = int(fps_input) if fps_input else DEFAULT_FPS
        except ValueError:
            fps = DEFAULT_FPS
        
        print(f"\n使用帧率: {fps} fps")
        results = convert_all_sensors(fps=fps, sync_mode=False)
        
    elif choice == '4':
        print("\n可用的传感器类型:")
        for name, config in SENSOR_DIRS.items():
            print(f"  {name}: {config['description']}")
        
        sensor = input("\n请输入传感器名称: ").strip()
        fps_input = input(f"请输入帧率 [默认{DEFAULT_FPS}]: ").strip()
        try:
            fps = int(fps_input) if fps_input else DEFAULT_FPS
        except ValueError:
            fps = DEFAULT_FPS
            
        if sensor:
            convert_single_sensor(sensor, fps)
        else:
            print("未输入传感器名称")
    
    else:
        # 默认使用原始帧率模式
        fps_dict, _ = calculate_native_fps_with_lidar_sync()
        
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for sensor_name, config in SENSOR_DIRS.items():
            input_dir = os.path.join(BASE_DIR, config['dir'])
            output_file = f"{sensor_name}_{timestamp}.mp4"
            output_path = os.path.join(OUTPUT_DIR, output_file)
            
            sensor_fps = fps_dict.get(sensor_name, DEFAULT_FPS)
            
            print(f"\n处理 {config['description']} ({sensor_name})...")
            print(f"  输入目录: {input_dir}")
            print(f"  帧率: {sensor_fps} fps")
            
            create_video_from_images(input_dir, config['pattern'], output_path, sensor_fps)
    
    print(f"\n视频保存目录: {OUTPUT_DIR}")
    print("\n完成!")
