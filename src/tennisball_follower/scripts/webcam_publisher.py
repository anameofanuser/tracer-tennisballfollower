#!/usr/bin/env python3

import time

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image


class WebcamPublisher(Node):
    def __init__(self):
        super().__init__("webcam_publisher")

        self.declare_parameter("device_index", 2)
        self.declare_parameter("image_topic", "/camera/image_raw")
        self.declare_parameter("camera_info_topic", "/camera/camera_info")
        self.declare_parameter("frame_id", "camera_link")
        self.declare_parameter("width", 1280)
        self.declare_parameter("height", 720)
        self.declare_parameter("fps", 60.0)
        self.declare_parameter("fourcc", "mjpeg")
        self.declare_parameter("flip_horizontal", False)

        self.device_index = int(self.get_parameter("device_index").value)
        self.image_topic = self.get_parameter("image_topic").value
        self.camera_info_topic = self.get_parameter("camera_info_topic").value
        self.frame_id = self.get_parameter("frame_id").value
        self.width = int(self.get_parameter("width").value)
        self.height = int(self.get_parameter("height").value)
        self.fps = float(self.get_parameter("fps").value)
        self.fourcc = str(self.get_parameter("fourcc").value).strip().lower()
        self.flip_horizontal = self.as_bool(self.get_parameter("flip_horizontal").value)

        self.cap = cv2.VideoCapture(self.device_index, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera at index {self.device_index}")

        self.apply_fourcc(self.cap, self.fourcc)

        if self.width > 0:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        if self.height > 0:
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        if self.fps > 0:
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)

        self.bridge = CvBridge()
        self.image_pub = self.create_publisher(Image, self.image_topic, 10)
        self.camera_info_pub = self.create_publisher(CameraInfo, self.camera_info_topic, 10)

        period = 1.0 / max(self.fps, 1.0)
        self.timer = self.create_timer(period, self.publish_frame)

        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.camera_info = self.make_camera_info(actual_width, actual_height)

        self.get_logger().info(f"device_index={self.device_index}")
        self.get_logger().info(f"resolution={actual_width}x{actual_height}")
        self.get_logger().info(f"fourcc={self.fourcc}")
        self.get_logger().info(f"image_topic={self.image_topic}")
        self.get_logger().info(f"flip_horizontal={self.flip_horizontal}")

    @staticmethod
    def apply_fourcc(cap: cv2.VideoCapture, fourcc: str) -> None:
        if fourcc in ("", "auto"):
            return
        if fourcc == "mjpeg":
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        elif fourcc == "yuyv":
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"YUYV"))

    @staticmethod
    def as_bool(value) -> bool:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on")

    def make_camera_info(self, width: int, height: int) -> CameraInfo:
        info = CameraInfo()
        info.width = width
        info.height = height
        info.distortion_model = "plumb_bob"
        fx = float(width)
        fy = float(width)
        cx = float(width) / 2.0
        cy = float(height) / 2.0
        info.k = [fx, 0.0, cx, 0.0, fy, cy, 0.0, 0.0, 1.0]
        info.d = [0.0, 0.0, 0.0, 0.0, 0.0]
        info.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        info.p = [fx, 0.0, cx, 0.0, 0.0, fy, cy, 0.0, 0.0, 0.0, 1.0, 0.0]
        return info

    def read_frame(self):
        for _ in range(5):
            ok, frame = self.cap.read()
            if ok:
                return frame
            time.sleep(0.01)
        return None

    def publish_frame(self):
        frame = self.read_frame()
        if frame is None:
            self.get_logger().warning("Failed to read frame from webcam")
            return

        if self.flip_horizontal:
            frame = cv2.flip(frame, 1)

        height, width = frame.shape[:2]
        if width != self.camera_info.width or height != self.camera_info.height:
            self.camera_info = self.make_camera_info(width, height)

        stamp = self.get_clock().now().to_msg()
        image_msg = self.bridge.cv2_to_imgmsg(frame, encoding="bgr8")
        image_msg.header.stamp = stamp
        image_msg.header.frame_id = self.frame_id

        camera_info_msg = self.camera_info
        camera_info_msg.header.stamp = stamp
        camera_info_msg.header.frame_id = self.frame_id

        self.image_pub.publish(image_msg)
        self.camera_info_pub.publish(camera_info_msg)

    def destroy_node(self):
        self.cap.release()
        super().destroy_node()


def main():
    rclpy.init()
    node = WebcamPublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
