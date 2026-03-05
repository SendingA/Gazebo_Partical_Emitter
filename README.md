# Gazebo Particle Emitter & LiDAR Simulation Toolkit

This project provides a set of tools for Gazebo Sim simulation environment, primarily used for:
- Particle emitter (fog/smoke) simulation scenes
- LiDAR sensor data collection and visualization
- Multi-sensor screenshots and video generation

## Requirements

- **Gazebo Sim** (version 8.x or higher, e.g., Harmonic/Garden)
- **Python 3.x**
- **Python dependencies**:
  ```bash
  pip install numpy matplotlib
  ```
- **System tools** (optional):
  ```bash
  sudo apt install ffmpeg scrot xdotool
  ```

## File Descriptions

### SDF Simulation Scene Files

| File | Description |
|------|-------------|
| `particle_emitter.sdf` | Basic particle emitter example with fog generator model |
| `particle_emitter_tutorial_sensor_scattering.sdf` | Complete simulation scene with particle emitter, GPU LiDAR, RGB camera, depth camera, and multi-sensor configuration |

### Python Tool Scripts

| File | Description |
|------|-------------|
| `save_lidar_data.py` | Subscribe to LiDAR topic and save raw point cloud data to text files |
| `save_lidar_images.py` | Subscribe to LiDAR topic and render point cloud data as multi-view visualization images |
| `save_lidar_scene.py` | Capture 3D scene screenshots using Gazebo GUI service (including LiDAR visualization) |
| `save_gazebo_screenshot.py` | Capture Gazebo window using system screenshot tools |
| `visualize_lidar.py` | Visualize saved LiDAR data files or subscribe to live data |
| `images_to_video.py` | Convert sensor image sequences to video files |

## Quick Start

### 1. Launch Simulation

**Run basic particle emitter scene:**
```bash
gz sim particle_emitter.sdf
```

**Run complete sensor simulation scene:**
```bash
gz sim particle_emitter_tutorial_sensor_scattering.sdf
```

> **Tip**: Press the play button (or press `Space`) to start the simulation

### 2. Control Particle Emitter

**Disable particle emission:**
```bash
gz topic -t /model/fog_generator/link/fog_link/particle_emitter/emitter/cmd \
   -m gz.msgs.ParticleEmitter -p 'emitting: {data: false}'
```

**Enable particle emission:**
```bash
gz topic -t /model/fog_generator/link/fog_link/particle_emitter/emitter/cmd \
   -m gz.msgs.ParticleEmitter -p 'emitting: {data: true}'
```

**Adjust particle emission rate:**
```bash
gz topic -t /model/fog_generator/link/fog_link/particle_emitter/emitter/cmd \
   -m gz.msgs.ParticleEmitter -p 'rate: {data: 100}'
```

## Data Collection Tools Usage

### Save Raw LiDAR Data

While the simulation is running, open another terminal and execute:

```bash
python3 save_lidar_data.py
```

- Data saved to: `/home/liushe10/gazebo_images/lidar/`
- Default save interval: 0.5 seconds
- Press `Ctrl+C` to stop

### Save LiDAR Visualization Images

```bash
python3 save_lidar_images.py
```

- Automatically generates multi-view rendered images of point clouds (3D view, top view, side view, front view)
- Images saved to: `/home/liushe10/gazebo_images/lidar_images/`

### Save Gazebo 3D Scene Screenshots

```bash
python3 save_lidar_scene.py
```

- Uses Gazebo's built-in screenshot service
- Requires Gazebo GUI to be running
- Images saved to: `/home/liushe10/gazebo_images/lidar_scene_screenshots/`

**Single screenshot mode:**
```bash
python3 save_lidar_scene.py --single
```

### Visualize Saved LiDAR Data

```bash
# Visualize a specific file
python3 visualize_lidar.py /path/to/lidar_data.txt

# Visualize all data in a directory
python3 visualize_lidar.py --dir /home/liushe10/gazebo_images/lidar/

# Subscribe and visualize in real-time
python3 visualize_lidar.py --live
```

### Convert Images to Video

```bash
# Convert all sensor images to video
python3 images_to_video.py

# Specify sensor type
python3 images_to_video.py --sensor rgb
python3 images_to_video.py --sensor depth
python3 images_to_video.py --sensor lidar_scene

# Sync mode (synchronize video duration across sensors)
python3 images_to_video.py --sync
```

- Videos saved to: `/home/liushe10/gazebo_images/videos/`
- Requires `ffmpeg` to be installed

## Data Output Directory Structure

```
/home/liushe10/gazebo_images/
├── lidar/                      # Raw LiDAR data text files
├── lidar_images/               # LiDAR visualization images
├── lidar_scene_screenshots/    # Gazebo 3D scene screenshots
├── lidar_visualizations/       # visualize_lidar.py output
├── rgb/                        # RGB camera images
├── depth/                      # Depth camera images
├── thermal/                    # Thermal camera images
└── videos/                     # Generated video files
```

## View Available Topics

List all Gazebo topics:
```bash
gz topic -l
```

View LiDAR topic data:
```bash
gz topic -e -t /lidar
```

## Troubleshooting

### Q: Simulation fails to start with missing texture file error
Some SDF files may reference external texture resources. You can:
1. Comment out the `<color_range_image>` tag in the SDF file
2. Or download the corresponding texture resource files

### Q: GUI fails to start
Try running in headless server mode:
```bash
gz sim -s particle_emitter_tutorial_sensor_scattering.sdf
```

### Q: LiDAR data subscription timeout
Ensure that:
1. Gazebo simulation is running and the play button has been pressed
2. LiDAR topic name is correct (use `gz topic -l` to check)

## License

This project is for learning and research purposes only.
