# CS 570 Final Project: Crazy Taxi Object Detection with YOLO & ROS 2

## Project Overview
This project integrates a custom-trained Ultralytics YOLO object detection model with a **ROS 2 Humble** publisher/subscriber pipeline designed for deployment on a **GoPiGo / Raspberry Pi 4B (Ubuntu 22.04 LTS)** robotics platform. The detector identifies three target classes from *Crazy Taxi* gameplay footage: **humans**, **buses**, and **semis**.

---

## Repository Structure
```text
CS570_FinalProject/
├── .devcontainer/                         # VS Code Dev Container (ROS 2 + Ultralytics + OpenCV)
├── .gitignore                             # Excludes raw dataset, build artifacts, and base weights
├── README.md                              # Project documentation and training experiments
├── training/
│   ├── data.yaml                          # Dataset paths and class definitions (human, bus, semi)
│   ├── train_yolo_50epochs.py             # Primary training script (YOLO26n, 50 epochs)
│   └── train_yolo.py                      # 20-epoch early-stop experiment script (YOLOv8n, 20 epochs)
├── weights/
│   ├── best_yolo26n_50epochs.pt           # Primary trained weights (YOLO26n, 50 epochs)
│   └── best.pt                            # 20-epoch experiment weights (YOLOv8n, 20 epochs)
├── results/
│   ├── training_metrics_50epochs.png      # Loss & mAP curves (50-epoch primary run)
│   ├── results_50epochs.csv               # Epoch-by-epoch metrics log (50-epoch run)
│   ├── training_metrics.png               # Loss & mAP curves (20-epoch experiment)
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

## 1. YOLO Model Training & Early-Stopping Experiment

### Primary Run: Full 50-Epoch Training (`yolo26n.pt`, `imgsz=640`, `batch=8`)
Our primary model was trained for **50 epochs** (~2.30 hours total) and saved to `weights/best_yolo26n_50epochs.pt`, with full epoch-by-epoch logs recorded in `results/results_50epochs.csv`.

| Checkpoint | Epoch | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Best Overall Model (`best_yolo26n_50epochs.pt`)** | 37 | **0.866** | **0.799** | **0.860** | **0.568** |
| **Peak mAP50** | 41 | 0.817 | 0.790 | **0.873** | 0.529 |
| **Final Epoch** | 50 | 0.800 | 0.645 | 0.820 | 0.527 |

![50-Epoch Primary Training Metrics](results/training_metrics_50epochs.png)

---

### Hypothesis Experiment: "Is 20 Epochs Enough?" (`yolov8n.pt`, `imgsz=416`, `batch=4`)
When analyzing the 50-epoch training graphs above—specifically `train/cls_loss` and `val/cls_loss`—the steepest drop occurs early on, and the loss curve visibly begins to flatten out around **epoch 20**. This raised a practical engineering question for edge deployment:

> **Hypothesis:** *If the classification loss curve starts flattening around epoch 20, is a shorter 20-epoch run with a lighter configuration (`yolov8n.pt`, `imgsz=416`) "good enough," and how much precision do we actually lose by stopping early?*

To test this, we ran a standalone 20-epoch experiment inside our CPU Docker container (`weights/best.pt`). Inference speed was fast at **11.0 ms/image** (~89.3 FPS on virtual CPU), producing the following per-class validation results:

| Class | Validation Images | Instances | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **All** | 101 | 204 | 0.720 | 0.615 | 0.630 | 0.366 |
| **human** | 73 | 192 | 0.803 | 0.734 | 0.804 | 0.404 |
| **bus** | 8 | 9 | 0.558 | 0.444 | 0.382 | 0.217 |
| **semi** | 3 | 3 | 0.799 | 0.667 | 0.702 | 0.476 |

![20-Epoch Experiment Training Metrics](results/training_metrics.png)

---

### Side-by-Side Comparison & Key Takeaway

| Run | Purpose | Model | Epochs | Image Size | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **50-Epoch Run** | Primary Model | `yolo26n.pt` | 50 | 640 | **0.866** | **0.799** | **0.860** *(Peak: 0.873)* | **0.568** |
| **20-Epoch Run** | "Is 20 Epochs Enough?" Test | `yolov8n.pt` | 20 | 416 | 0.720 | 0.615 | 0.630 | 0.366 |
| **Difference** | Impact of Stopping Early | — | -30 | -224 | **-0.146 (-16.9%)** | **-0.184 (-23.0%)** | **-0.230 (-26.7%)** | **-0.202 (-35.6%)** |

**Conclusion:** Although the classification loss curve appears to flatten around epoch 20, stopping there with a lighter setup is **not** enough to match full training performance. Precision dropped by **16.9%** (from `0.866` to `0.720`) and overall mAP50 dropped by **26.7%** (from `0.860` to `0.630`), with minority classes like `bus` (only 9 validation instances) struggling the most. While the 20-epoch model detects frequent classes like `human` (`0.804` mAP50) reliably and runs fast on CPU, continuing past epoch 20 (peaking between epochs 37 and 41) is what unlocks high overall precision and tighter bounding-box accuracy.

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
# Run with the primary 50-epoch YOLO26n weights
ros2 run crazy_taxi_pkg yolo_subscriber --ros-args -p weights:=/workspaces/CS570_FinalProject/weights/best_yolo26n_50epochs.pt

# Or run with the lighter 20-epoch experiment weights (default)
ros2 run crazy_taxi_pkg yolo_subscriber
```

**Terminal 2 — Start the Camera Publisher:**
```bash
# On the Raspberry Pi (live camera)
ros2 run crazy_taxi_pkg camera_publisher

# Inside Docker (using a test video file)
ros2 run crazy_taxi_pkg camera_publisher --ros-args -p source:=/path/to/test_video.mp4
```

---

## Team & Environment
* **Course:** CS 570 — Artificial Intelligence in Robotics (Central Connecticut State University)
* **Development Environment:** VS Code Dev Containers (Docker), ROS 2 Humble, Python 3, Ultralytics YOLO, OpenCV
* **Target Hardware:** GoPiGo / Raspberry Pi 4B (Ubuntu 22.04 LTS)
* **Authors:** Aditya Parichark and Ben Segee