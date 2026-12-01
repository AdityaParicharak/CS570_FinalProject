import os
import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from ultralytics import YOLO


class YoloSubscriber(Node):
    """ROS 2 node that subscribes to camera frames, runs YOLO inference, and saves annotated output."""

    def __init__(self):
        super().__init__('yolo_subscriber')

        self.declare_parameter('weights', '/workspaces/CS570_FinalProject/weights/best.pt')
        self.declare_parameter('output_dir', '/workspaces/CS570_FinalProject/results')

        weights_path = self.get_parameter('weights').value
        self.output_dir = self.get_parameter('output_dir').value
        os.makedirs(self.output_dir, exist_ok=True)

        # Use trained weights if present; otherwise fall back to pretrained yolov8n for testing
        if os.path.exists(weights_path):
            self.get_logger().info(f'Loading trained YOLO weights: {weights_path}')
            self.model = YOLO(weights_path)
        else:
            self.get_logger().warn(f'{weights_path} not found. Using yolov8n.pt for testing.')
            self.model = YOLO('yolov8n.pt')

        self.bridge = CvBridge()
        self.video_writer = None
        self.frame_count = 0

        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.listener_callback,
            10
        )
        self.get_logger().info('Listening on /camera/image_raw for YOLO inference...')

    def listener_callback(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        # Run YOLO inference and draw bounding boxes
        results = self.model(frame, verbose=False)
        annotated_frame = results[0].plot()

        # Initialize video writer on the first received frame
        if self.video_writer is None:
            height, width, _ = annotated_frame.shape
            out_video = os.path.join(self.output_dir, 'annotated_output.mp4')
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.video_writer = cv2.VideoWriter(out_video, fourcc, 10.0, (width, height))
            self.get_logger().info(f'Saving annotated video to {out_video}')

        self.video_writer.write(annotated_frame)
        self.frame_count += 1

        # Save a sample image every 20 frames for your README.md
        if self.frame_count % 20 == 1:
            sample_path = os.path.join(self.output_dir, 'sample_detection.jpg')
            cv2.imwrite(sample_path, annotated_frame)

    def destroy_node(self):
        if self.video_writer is not None:
            self.video_writer.release()
            self.get_logger().info(f'Saved {self.frame_count} annotated frames cleanly.')
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = YoloSubscriber()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()