# CS 570 Final Project: Crazy Taxi Object Detection with YOLO & ROS 2

## Project Overview
This project integrates a custom-trained Ultralytics YOLO object detection model with a **ROS 2 Humble** publisher/subscriber pipeline designed for deployment on a **GoPiGo / Raspberry Pi 4B (Ubuntu 22.04 LTS)** robotics platform. The detector identifies three target classes from *Crazy Taxi* gameplay footage: **humans**, **buses**, and **semis**.

---

## Repository Structure
```text
CS570_FinalProject/
├── .devcontainer/                         # VS Code Dev Container (ROS 2 + Ultralytics + OpenCV)
├── .gitignore                             # Excludes raw dataset, build artifacts, and base weights
├── README.md                              # Project documentation and training results
├── training/
│   ├── data.yaml                          # Dataset paths and class definitions (human, bus, semi)
│   ├── train_yolo.py                      # Baseline training script (YOLOv8n, 20 epochs)
│   └── train_yolo_50epochs.py             # Extended training script (YOLO26n, 50 epochs)
├── weights/
│   ├── best.pt                            # Trained baseline weights (YOLOv8n, 20 epochs)
│   └── best_yolo26n_50epochs.pt           # Trained upgraded weights (YOLO26n, 50 epochs)
├── results/
│   ├── training_metrics.png               # Loss & mAP curves (20-epoch baseline)
│   ├── training_metrics_50epochs.png      # Loss & mAP curves (50-epoch run)
│   ├── results_50epochs.csv               # Epoch-by-epoch metrics log (50-epoch run)
│   └── sample_detection.jpg               # Sample annotated output frame from ROS 2 node
└── ros2_ws/
    └── src/
        └── crazy_taxi_pkg/
            ├── package.xml
            ├── setup.py
            └── crazy_taxi_pkg/
                ├── camera_publisher.py    # Publishes camera/video frames to /camera/image_raw
                └── yolo_subscriber.py     # Subscribes to /camera/image_raw and runs YOLO inference
```

---

## Dataset
Frames were extracted from clipped *Crazy Taxi* gameplay footage and annotated in YOLO format across 3 classes:
* **`0`: `human`**
* **`1`: `bus`**
* **`2`: `semi`**

| Split | Images |
| :--- | :---: |
| **Training (`images/train`)** | 401 |
| **Validation (`images/val`)** | 101 |
| **Total** | **502** |

*(Raw dataset images and labels are stored locally in `YOLO_Dataset/` and excluded from version control via `.gitignore`.)*

---

## 1. YOLO Model Training & Results

We ran two training experiments to compare a fast, lightweight CPU baseline against an extended, higher-resolution run.

### Experiment Comparison Summary
| Experiment | Base Model | Epochs | Image Size | Batch Size | Best Precision (P) | Best Recall (R) | Best mAP50 | Best mAP50-95 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Run 1 (Baseline)** | `yolov8n.pt` | 20 | 416 | 4 | 0.720 | 0.615 | 0.630 | 0.366 |
| **Run 2 (Extended)** | `yolo26n.pt` | 50 | 640 | 8 | **0.866** | **0.799** | **0.860** *(Peak: 0.873)* | **0.568** |

Increasing training from 20 to 50 epochs and raising the input resolution from `416` to `640` improved peak **mAP50 by +0.243** (a **38.6% relative increase** over the baseline).

---

### Run 1: Baseline Model (`yolov8n.pt`, 20 Epochs, `imgsz=416`)
Trained inside the Docker Dev Container on CPU (`weights/best.pt`). Average inference speed measured **11.0 ms/image** (~89.3 FPS on virtual CPU), making it lightweight for edge deployment.

| Class | Validation Images | Instances | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **All** | 101 | 204 | 0.720 | 0.615 | 0.630 | 0.366 |
| **human** | 73 | 192 | 0.803 | 0.734 | 0.804 | 0.404 |
| **bus** | 8 | 9 | 0.558 | 0.444 | 0.382 | 0.217 |
| **semi** | 3 | 3 | 0.799 | 0.667 | 0.702 | 0.476 |

*Observation:* Strong detection on `human` (0.804 mAP50) and `semi` (0.702 mAP50), while `bus` scored lower (0.382 mAP50) due to class imbalance (only 9 bus instances in the validation set compared to 192 humans).

![20-Epoch Baseline Training Metrics](results/training_metrics.png)

---

### Run 2: Extended Model (`yolo26n.pt`, 50 Epochs, `imgsz=640`)
Trained for 50 epochs (~2.30 hours total) with `batch=8` (`weights/best_yolo26n_50epochs.pt`). Full epoch-by-epoch logs are saved in `results/results_50epochs.csv`.

| Checkpoint | Epoch | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Best Overall Model (`best_yolo26n_50epochs.pt`)** | 37 | 0.866 | 0.799 | 0.860 | 0.568 |
| **Peak mAP50** | 41 | 0.817 | 0.790 | 0.873 | 0.529 |
| **Final Epoch** | 50 | 0.800 | 0.645 | 0.820 | 0.527 |

![50-Epoch Extended Training Metrics](results/training_metrics_50epochs.png)

---

## 2. ROS 2 Architecture (`crazy_taxi_pkg`)

The ROS 2 package uses `rclpy`, `sensor_msgs`, `cv_bridge`, OpenCV, and Ultralytics YOLO to separate image capture from object detection:

1. **`camera_publisher` (`camera_publisher.py`)**
   * Captures frames from a live camera (`source:=0` on the Raspberry Pi) or a recorded `.mp4` test clip inside Docker.
   * Converts OpenCV frames into `sensor_msgs/msg/Image` messages via `CvBridge` and publishes them to `/camera/image_raw` at 10 FPS.
2. **`yolo_subscriber` (`yolo_subscriber.py`)**
   * Subscribes to `/camera/image_raw` and runs real-time YOLO inference on each frame.
   * Draws bounding boxes and class labels, saves an annotated video (`results/annotated_output.mp4`), and periodically saves sample detection snapshots (`results/sample_detection.jpg`).

### Sample ROS 2 Detection Output
![Sample ROS 2 Detection](results/sample_detection.jpg)

---

## 3. Setup, Build & Run Instructions

### Build the ROS 2 Workspace
From inside the Dev Container (or on the Raspberry Pi 4B running Ubuntu 22.04 + ROS 2 Humble):
```bash
cd ros2_ws
colcon build
source install/setup.bash
```

### Run the Nodes
Open **two terminals** (run `source ros2_ws/install/setup.bash` in both):

**Terminal 1 — Start the YOLO Subscriber:**
```bash
# Run with the 20-epoch baseline weights (default)
ros2 run crazy_taxi_pkg yolo_subscriber

# Or run with the 50-epoch YOLO26n weights
ros2 run crazy_taxi_pkg yolo_subscriber --ros-args -p weights:=/workspaces/CS570_FinalProject/weights/best_yolo26n_50epochs.pt
```

**Terminal 2 — Start the Camera Publisher:**
```bash
# On the Raspberry Pi (live camera)
ros2 run crazy_taxi_pkg camera_publisher

# Inside Docker (using a test video file)
ros2 run crazy_taxi_pkg camera_publisher --ros-args -p source:=/path/to/test_video.mp4
```

---