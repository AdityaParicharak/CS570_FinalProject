import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class CameraPublisher(Node):
    """ROS 2 node that reads frames from a camera or video file and publishes them."""

    def __init__(self):
        super().__init__('camera_publisher')

        # Default '0' uses the live camera on the RPi; pass a video file path to test in Docker
        self.declare_parameter('source', '0')
        source_param = str(self.get_parameter('source').value)
        video_source = int(source_param) if source_param.isdigit() else source_param

        self.publisher_ = self.create_publisher(Image, '/camera/image_raw', 10)
        self.bridge = CvBridge()
        self.cap = cv2.VideoCapture(video_source)

        if not self.cap.isOpened():
            self.get_logger().error(f'Could not open video source: {video_source}')
        else:
            self.get_logger().info(f'Streaming frames from {video_source} to /camera/image_raw')

        # Publish at 10 frames per second (every 0.1 seconds)
        self.timer = self.create_timer(0.1, self.timer_callback)

    def timer_callback(self):
        if not self.cap.isOpened():
            return

        ret, frame = self.cap.read()
        if not ret:
            self.get_logger().info('End of video stream reached.')
            return

        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        self.publisher_.publish(msg)

    def destroy_node(self):
        if self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = CameraPublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()