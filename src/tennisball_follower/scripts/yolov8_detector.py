#!/usr/bin/env python3

import os
import sys
import time

import cv2
import rclpy
import yaml
from cv_bridge import CvBridge, CvBridgeError
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image
from std_msgs.msg import String

from tennisball_follower.msg import BoundingBox2D, BoundingBoxes2D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preview_overlay import draw_detections, draw_preview_hud
from yolo_onnx_inference import YoloOnnxEngine


class Yolov8OnnxDetector(Node):
    def __init__(self):
        super().__init__("yolov8_detector")

        self.declare_parameter("image_topic", "/camera/image_raw")
        self.declare_parameter("camera_info_topic", "/camera/camera_info")
        self.declare_parameter("bbox_topic", "/yolov8/bounding_boxes")
        self.declare_parameter("model_path", "")
        self.declare_parameter("class_names_yaml", "")
        self.declare_parameter("device", "cpu")
        self.declare_parameter("conf_threshold", 0.50)
        self.declare_parameter("nms_threshold", 0.45)
        self.declare_parameter("imgsz", 640)
        self.declare_parameter("show_preview", True)
        self.declare_parameter("preview_window", "tennisball_detection")
        self.declare_parameter("follower_debug_topic", "/tennis_ball_follower/debug_text")

        self.image_topic = self.get_parameter("image_topic").value
        self.camera_info_topic = self.get_parameter("camera_info_topic").value
        self.bbox_topic = self.get_parameter("bbox_topic").value
        self.model_path = self.get_parameter("model_path").value
        self.class_names_yaml = self.get_parameter("class_names_yaml").value
        self.device = str(self.get_parameter("device").value).strip().lower()
        self.conf_threshold = float(self.get_parameter("conf_threshold").value)
        self.nms_threshold = float(self.get_parameter("nms_threshold").value)
        self.imgsz = int(self.get_parameter("imgsz").value)
        self.show_preview = self.as_bool(self.get_parameter("show_preview").value)
        self.preview_window = str(self.get_parameter("preview_window").value)
        self.follower_debug_topic = str(self.get_parameter("follower_debug_topic").value)

        if not self.model_path:
            raise RuntimeError("Parameter 'model_path' is required")
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"ONNX model not found: {self.model_path}")

        self.bridge = CvBridge()
        self.class_names = self.load_class_names()
        self.engine = YoloOnnxEngine(
            model_path=self.model_path,
            class_names=self.class_names,
            device=self.device,
            conf_threshold=self.conf_threshold,
            nms_threshold=self.nms_threshold,
            imgsz=self.imgsz,
        )
        self.latest_camera_info = None
        self.preview_frame_count = 0
        self.preview_fps_start = time.monotonic()
        self.preview_fps = 0.0
        self.latest_follower_debug = ""

        self.bbox_pub = self.create_publisher(BoundingBoxes2D, self.bbox_topic, 10)
        self.create_subscription(Image, self.image_topic, self.image_callback, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, self.camera_info_topic, self.camera_info_callback, qos_profile_sensor_data)
        self.create_subscription(String, self.follower_debug_topic, self.follower_debug_callback, 10)

        self.get_logger().info(f"image_topic={self.image_topic}")
        self.get_logger().info(f"bbox_topic={self.bbox_topic}")
        self.get_logger().info(f"model_path={self.model_path}")
        self.get_logger().info(f"class_names_yaml={self.class_names_yaml}")
        self.get_logger().info(f"device={self.device}")
        self.get_logger().info(f"onnxruntime_providers={self.engine.active_providers}")
        self.get_logger().info(f"show_preview={self.show_preview}")

    @staticmethod
    def as_bool(value) -> bool:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on")

    def follower_debug_callback(self, msg):
        self.latest_follower_debug = msg.data

    def load_class_names(self):
        if not self.class_names_yaml:
            return []
        try:
            with open(self.class_names_yaml, "r", encoding="utf-8") as stream:
                config = yaml.safe_load(stream) or {}
            names = config.get("names", [])
            if isinstance(names, dict):
                ordered_keys = sorted(names.keys(), key=lambda key: int(key))
                return [str(names[key]) for key in ordered_keys]
            if isinstance(names, list):
                return [str(name) for name in names]
            self.get_logger().warning(f"Invalid 'names' field in {self.class_names_yaml}")
        except Exception as exc:
            self.get_logger().warning(f"Failed to load class names from {self.class_names_yaml}: {exc}")
        return []

    def camera_info_callback(self, msg):
        self.latest_camera_info = msg

    def image_callback(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except CvBridgeError as exc:
            self.get_logger().warning(f"CvBridge conversion failed: {exc}")
            return

        try:
            detections = self.engine.detect(frame)
        except Exception as exc:
            self.get_logger().warning(f"YOLOv8 ONNX inference failed: {exc}")
            return

        msg_out = BoundingBoxes2D()
        msg_out.header = msg.header

        for detection in detections:
            bbox = BoundingBox2D()
            bbox.header = msg.header
            bbox.id = int(detection["class_id"])
            bbox.class_name = detection["class_name"]
            bbox.probability = float(detection["score"])
            bbox.xmin = int(detection["xmin"])
            bbox.ymin = int(detection["ymin"])
            bbox.xmax = int(detection["xmax"])
            bbox.ymax = int(detection["ymax"])
            msg_out.boxes.append(bbox)

        self.bbox_pub.publish(msg_out)

        if self.show_preview:
            self.preview_frame_count += 1
            elapsed = time.monotonic() - self.preview_fps_start
            if elapsed >= 0.5:
                self.preview_fps = self.preview_frame_count / elapsed
                self.preview_frame_count = 0
                self.preview_fps_start = time.monotonic()

            vis = draw_detections(frame, detections)
            provider = self.engine.active_providers[0]
            vis = draw_preview_hud(
                vis,
                fps=self.preview_fps,
                det_count=len(detections),
                provider=provider,
                follower_debug=self.latest_follower_debug,
            )
            cv2.imshow(self.preview_window, vis)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.get_logger().info("Preview closed by user (q); detection keeps running")


def main():
    rclpy.init()
    node = Yolov8OnnxDetector()
    try:
        rclpy.spin(node)
    finally:
        if node.show_preview:
            cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
