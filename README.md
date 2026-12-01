# CS570_FinalProject


### Training Results (YOLOv8n, 20 Epochs, imgsz=416)
| Class | Validation Images | Instances | Precision (P) | Recall (R) | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **All** | 101 | 204 | 0.720 | 0.615 | 0.630 | 0.366 |
| **human** | 73 | 192 | 0.803 | 0.734 | 0.804 | 0.404 |
| **bus** | 8 | 9 | 0.558 | 0.444 | 0.382 | 0.217 |
| **semi** | 3 | 3 | 0.799 | 0.667 | 0.702 | 0.476 |

![Training Metrics](results/training_metrics.png)