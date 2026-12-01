from ultralytics import YOLO

def main():
    model = YOLO("yolov8n.pt")

    model.train(
        data="/workspaces/CS570_FinalProject/training/data.yaml",
        epochs=20,        # Lowered from 40 so CPU training finishes much faster
        imgsz=416,        # Uses less RAM and runs faster on the Raspberry Pi
        batch=4,          # Processes 4 images at a time instead of 16
        workers=0,        # Prevents Docker shared-memory (/dev/shm) crashes
        project="/workspaces/CS570_FinalProject/training/runs",
        name="crazy_taxi"
    )

if __name__ == "__main__":
    main()