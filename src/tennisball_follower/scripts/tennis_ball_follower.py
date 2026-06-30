#!/usr/bin/env python3

import yaml

import rclpy
from geometry_msgs.msg import Twist
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo
from std_msgs.msg import String

from tennisball_follower.msg import BoundingBoxes2D


class TennisBallFollower(Node):
    def __init__(self):
        super().__init__("tennis_ball_follower")

        self.declare_parameter("bbox_topic", "/yolov8/bounding_boxes")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("camera_info_topic", "/camera/camera_info")
        self.declare_parameter("debug_topic", "/tennis_ball_follower/debug_text")

        self.declare_parameter("class_names_yaml", "")
        self.declare_parameter("target_class_name", "")
        self.declare_parameter("target_class_index", -1)
        self.declare_parameter("prob_threshold", 0.50)

        self.declare_parameter("image_width", 1280)
        self.declare_parameter("image_height", 720)

        self.declare_parameter("kp_ang", 0.9)
        self.declare_parameter("ki_ang", 0.0)
        self.declare_parameter("kd_ang", 0.0)
        self.declare_parameter("integral_max_ang", 0.30)
        self.declare_parameter("kp_lin", 0.25)
        self.declare_parameter("max_linear", 0.18)
        self.declare_parameter("max_angular", 0.45)
        self.declare_parameter("center_tolerance", 0.10)
        self.declare_parameter("angular_deadband", 0.0)
        self.declare_parameter("target_area_ratio", 0.06)
        self.declare_parameter("search_angular", 0.12)
        self.declare_parameter("search_linear", 0.0)
        self.declare_parameter("stop_distance_area_ratio", 0.10)
        self.declare_parameter("stop_cy_ratio", 0.82)
        self.declare_parameter("stop_bottom_ratio", 0.92)
        self.declare_parameter("stop_release_cy_ratio", 0.76)
        self.declare_parameter("stop_release_bottom_ratio", 0.88)
        self.declare_parameter("stop_center_tolerance", 0.10)

        self.declare_parameter("error_filter_alpha", 0.30)
        self.declare_parameter("lost_timeout", 0.8)
        self.declare_parameter("cmd_rate_hz", 10.0)

        self.bbox_topic = self.get_parameter("bbox_topic").value
        self.cmd_vel_topic = self.get_parameter("cmd_vel_topic").value
        self.camera_info_topic = self.get_parameter("camera_info_topic").value
        self.debug_topic = self.get_parameter("debug_topic").value

        self.class_names_yaml = self.get_parameter("class_names_yaml").value
        self.target_class_name = str(self.get_parameter("target_class_name").value).strip()
        self.target_class_index = int(self.get_parameter("target_class_index").value)
        self.prob_threshold = float(self.get_parameter("prob_threshold").value)

        self.image_width = int(self.get_parameter("image_width").value)
        self.image_height = int(self.get_parameter("image_height").value)
        self.got_camera_info = False

        self.kp_ang = float(self.get_parameter("kp_ang").value)
        self.ki_ang = float(self.get_parameter("ki_ang").value)
        self.kd_ang = float(self.get_parameter("kd_ang").value)
        self.integral_max_ang = float(self.get_parameter("integral_max_ang").value)
        self.kp_lin = float(self.get_parameter("kp_lin").value)
        self.max_linear = float(self.get_parameter("max_linear").value)
        self.max_angular = float(self.get_parameter("max_angular").value)
        self.center_tolerance = float(self.get_parameter("center_tolerance").value)
        self.angular_deadband = float(self.get_parameter("angular_deadband").value)
        self.target_area_ratio = float(self.get_parameter("target_area_ratio").value)
        self.search_angular = float(self.get_parameter("search_angular").value)
        self.search_linear = float(self.get_parameter("search_linear").value)
        self.stop_distance_area_ratio = float(self.get_parameter("stop_distance_area_ratio").value)
        self.stop_cy_ratio = float(self.get_parameter("stop_cy_ratio").value)
        self.stop_bottom_ratio = float(self.get_parameter("stop_bottom_ratio").value)
        self.stop_release_cy_ratio = float(self.get_parameter("stop_release_cy_ratio").value)
        self.stop_release_bottom_ratio = float(self.get_parameter("stop_release_bottom_ratio").value)
        self.stop_center_tolerance = float(self.get_parameter("stop_center_tolerance").value)

        self.error_filter_alpha = float(self.get_parameter("error_filter_alpha").value)
        self.lost_timeout = float(self.get_parameter("lost_timeout").value)
        self.cmd_rate_hz = float(self.get_parameter("cmd_rate_hz").value)

        self.model_class_names = self.load_model_class_names()
        self.target_label = self.resolve_target_label()

        self.last_detection_time = None
        self.filtered_error = 0.0
        self.prev_filtered_error = None
        self.error_integral_ang = 0.0
        self.last_control_time = None
        self.latest_target = None
        self.state = "SEARCH"
        self.stop_latched = False

        self.cmd_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.debug_pub = self.create_publisher(String, self.debug_topic, 10)

        self.create_subscription(BoundingBoxes2D, self.bbox_topic, self.bbox_callback, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, self.camera_info_topic, self.camera_info_callback, qos_profile_sensor_data)
        self.timer = self.create_timer(1.0 / self.cmd_rate_hz, self.control_loop)

        self.get_logger().info(f"bbox_topic={self.bbox_topic}")
        self.get_logger().info(f"cmd_vel_topic={self.cmd_vel_topic}")
        self.get_logger().info(f"target_label={self.target_label}")

    def camera_info_callback(self, msg):
        if msg.width > 0 and msg.height > 0:
            self.image_width = msg.width
            self.image_height = msg.height
            if not self.got_camera_info:
                self.get_logger().info(
                    f"CameraInfo received: width={self.image_width} height={self.image_height}"
                )
            self.got_camera_info = True

    def clamp(self, value, low, high):
        return max(low, min(high, value))

    def publish_cmd(self, linear_x, angular_z):
        msg = Twist()
        msg.linear.x = linear_x
        msg.angular.z = angular_z
        self.cmd_pub.publish(msg)

    def publish_debug(self, text):
        self.debug_pub.publish(String(data=text))
        self.get_logger().info(text)

    def normalize_class_name(self, name):
        return str(name).strip().lower().replace("-", "_").replace(" ", "_")

    def normalize_label_list(self, names):
        normalized = []
        for name in names:
            normalized_name = self.normalize_class_name(name)
            if normalized_name and normalized_name not in normalized:
                normalized.append(normalized_name)
        return normalized

    def match_target_class(self, class_name):
        return self.normalize_class_name(class_name) == self.target_label

    def load_model_class_names(self):
        yaml_path = str(self.class_names_yaml).strip()
        if not yaml_path:
            return []
        try:
            with open(yaml_path, "r", encoding="utf-8") as stream:
                config = yaml.safe_load(stream) or {}
            names = config.get("names", [])
            if isinstance(names, dict):
                ordered_keys = sorted(names.keys(), key=lambda key: int(key))
                return [str(names[key]) for key in ordered_keys]
            if isinstance(names, list):
                return [str(name) for name in names]
            self.get_logger().warning(f"Invalid 'names' field in {yaml_path}")
        except Exception as exc:
            self.get_logger().warning(f"Failed to load {yaml_path}: {exc}")
        return []

    def resolve_target_label(self):
        normalized_names = self.normalize_label_list(self.model_class_names)
        if self.target_class_name:
            normalized_target_name = self.normalize_class_name(self.target_class_name)
            if normalized_target_name in normalized_names:
                return normalized_target_name
            self.get_logger().warning(
                f"target_class_name '{self.target_class_name}' not found, available={self.model_class_names}"
            )

        if 0 <= self.target_class_index < len(normalized_names):
            return normalized_names[self.target_class_index]

        if len(normalized_names) == 1:
            return normalized_names[0]

        if normalized_names:
            self.get_logger().warning(
                f"Multiple classes found but no valid target selected, fallback to index 0: {self.model_class_names}"
            )
            return normalized_names[0]

        self.get_logger().warning("No class names configured, fallback to 'sports_ball'")
        return "sports_ball"

    def pick_best_target(self, boxes_msg):
        best = None
        best_score = -1.0
        img_cx = self.image_width / 2.0

        for box in boxes_msg.boxes:
            cls_name = box.class_name
            prob = float(box.probability)

            if not self.match_target_class(cls_name):
                continue
            if prob < self.prob_threshold:
                continue

            xmin = int(box.xmin)
            xmax = int(box.xmax)
            ymin = int(box.ymin)
            ymax = int(box.ymax)

            width = max(0, xmax - xmin)
            height = max(0, ymax - ymin)
            area = float(width * height)
            if area <= 1.0:
                continue

            cx = (xmin + xmax) / 2.0
            center_bonus = 1.0 - abs(cx - img_cx) / max(1.0, img_cx)
            score = area + prob * 2000.0 + center_bonus * 500.0

            if score > best_score:
                best_score = score
                best = {
                    "class_name": cls_name,
                    "prob": prob,
                    "xmin": xmin,
                    "xmax": xmax,
                    "ymin": ymin,
                    "ymax": ymax,
                    "cx": cx,
                    "cy": (ymin + ymax) / 2.0,
                    "width": width,
                    "height": height,
                    "area": area,
                }

        return best

    def bbox_callback(self, msg):
        target = self.pick_best_target(msg)
        if target is not None:
            self.latest_target = target
            self.last_detection_time = self.get_clock().now()

    def target_metrics(self, target):
        img_w = float(self.image_width)
        img_h = float(self.image_height)
        area_ratio = target["area"] / max(1.0, img_w * img_h)
        cy_ratio = target["cy"] / max(1.0, img_h)
        bottom_ratio = float(target["ymax"]) / max(1.0, img_h)
        return area_ratio, cy_ratio, bottom_ratio

    def should_stop(self, target, error_x_norm):
        area_ratio, cy_ratio, bottom_ratio = self.target_metrics(target)
        centered = abs(error_x_norm) < self.stop_center_tolerance

        if self.stop_latched:
            if not centered:
                self.stop_latched = False
                return False, "off_center"
            if (
                cy_ratio < self.stop_release_cy_ratio
                and bottom_ratio < self.stop_release_bottom_ratio
                and area_ratio < self.stop_distance_area_ratio
            ):
                self.stop_latched = False
                return False, "released"
            return True, (
                f"hold cy={cy_ratio:.3f} bot={bottom_ratio:.3f} "
                f"err={error_x_norm:.3f}"
            )

        if not centered:
            return False, f"need_center err={error_x_norm:.3f}"

        if cy_ratio >= self.stop_cy_ratio:
            self.stop_latched = True
            return True, f"cy_ratio={cy_ratio:.3f}>={self.stop_cy_ratio:.3f}"
        if bottom_ratio >= self.stop_bottom_ratio:
            self.stop_latched = True
            return True, f"bottom={bottom_ratio:.3f}>={self.stop_bottom_ratio:.3f}"
        if area_ratio >= self.stop_distance_area_ratio:
            self.stop_latched = True
            return True, f"area_ratio={area_ratio:.4f}>={self.stop_distance_area_ratio:.4f}"
        return False, ""

    def target_visible(self):
        if self.latest_target is None or self.last_detection_time is None:
            return False
        return (self.get_clock().now() - self.last_detection_time) <= Duration(seconds=self.lost_timeout)

    def reset_angular_pid_state(self):
        self.prev_filtered_error = None
        self.error_integral_ang = 0.0

    def reset_angular_controller(self):
        self.reset_angular_pid_state()
        self.filtered_error = 0.0

    def compute_angular(self, filtered_error, dt):
        if abs(filtered_error) < self.angular_deadband:
            self.reset_angular_pid_state()
            return 0.0, 0.0, 0.0, 0.0

        if self.prev_filtered_error is None or dt <= 1e-4:
            d_error = 0.0
        else:
            d_error = (filtered_error - self.prev_filtered_error) / dt

        if self.ki_ang > 0.0:
            self.error_integral_ang += filtered_error * dt
            self.error_integral_ang = self.clamp(
                self.error_integral_ang,
                -self.integral_max_ang,
                self.integral_max_ang,
            )
        else:
            self.error_integral_ang = 0.0

        p_term = -self.kp_ang * filtered_error
        i_term = -self.ki_ang * self.error_integral_ang
        d_term = -self.kd_ang * d_error
        angular_z = self.clamp(
            p_term + i_term + d_term,
            -self.max_angular,
            self.max_angular,
        )
        self.prev_filtered_error = filtered_error
        return angular_z, p_term, i_term, d_term

    def control_loop(self):
        linear_x = 0.0
        angular_z = 0.0

        img_w = float(self.image_width)
        img_h = float(self.image_height)
        img_cx = img_w / 2.0

        if self.target_visible():
            target = self.latest_target
            error_x = target["cx"] - img_cx
            error_x_norm = error_x / max(1.0, img_cx)
            self.filtered_error = (
                (1.0 - self.error_filter_alpha) * self.filtered_error
                + self.error_filter_alpha * error_x_norm
            )

            now = self.get_clock().now()
            if self.last_control_time is not None:
                dt = (now - self.last_control_time).nanoseconds * 1e-9
            else:
                dt = 1.0 / max(self.cmd_rate_hz, 1.0)
            self.last_control_time = now

            area_ratio, cy_ratio, bottom_ratio = self.target_metrics(target)
            angular_z, p_term, i_term, d_term = self.compute_angular(self.filtered_error, dt)

            stop_now, stop_reason = self.should_stop(target, error_x_norm)
            if stop_now:
                self.state = "STOP"
                linear_x = 0.0
                angular_z = 0.0
                self.reset_angular_pid_state()
            else:
                self.state = "TRACK"
                if abs(self.filtered_error) < self.center_tolerance:
                    linear_x = self.kp_lin * (self.target_area_ratio - area_ratio)
                    linear_x = self.clamp(linear_x, 0.0, self.max_linear)
                else:
                    linear_x = 0.0

            pid_tag = "PD" if self.kd_ang > 0.0 else ("PID" if self.ki_ang > 0.0 else "P")
            debug_text = (
                f"[{self.state}] cls={target['class_name']} prob={target['prob']:.2f} "
                f"cx={target['cx']:.1f}/{img_cx:.1f} "
                f"err={error_x_norm:.3f} ferr={self.filtered_error:.3f} db={self.angular_deadband:.3f} "
                f"{pid_tag}(p={p_term:.3f} i={i_term:.3f} d={d_term:.3f}) "
                f"area={area_ratio:.4f} cy={cy_ratio:.3f} bot={bottom_ratio:.3f} "
                f"stop={stop_reason or '-'} "
                f"cmd=({linear_x:.3f}, {angular_z:.3f})"
            )
            self.publish_debug(debug_text)
        else:
            self.stop_latched = False
            self.state = "SEARCH"
            self.last_control_time = None
            self.reset_angular_controller()
            linear_x = self.search_linear
            angular_z = self.search_angular
            debug_text = (
                f"[{self.state}] target lost "
                f"cmd=({linear_x:.3f}, {angular_z:.3f}) "
                f"img=({self.image_width}x{self.image_height})"
            )
            self.publish_debug(debug_text)

        self.publish_cmd(linear_x, angular_z)

    def stop(self):
        self.publish_cmd(0.0, 0.0)
        self.publish_cmd(0.0, 0.0)


def main():
    rclpy.init()
    node = TennisBallFollower()
    try:
        rclpy.spin(node)
    finally:
        node.stop()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
