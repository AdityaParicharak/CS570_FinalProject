
from ultralytics import YOLO

def main():

    # Load a pretrained YOLO26 Nano model
    model = YOLO("yolo26n.pt")

    # Train the model using your dataset
    results = model.train(
        data="YOLO_Dataset/data.yaml",
        epochs=50,
        imgsz=640,
        batch=8,
        name="crazy_taxi_detection"
    )

    print("Training completed!")

    # Display validation results
    metrics = model.val()

    print("\nValidation Results:")
    print(metrics.results_dict)


if __name__ == "__main__":
    main()
