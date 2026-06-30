from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = FindPackageShare("tennisball_follower")
    default_yaml = PathJoinSubstitution([package_share, "config", "data.yaml"])

    return LaunchDescription([
        DeclareLaunchArgument("image_topic", default_value="/camera/image_raw"),
        DeclareLaunchArgument("camera_info_topic", default_value="/camera/camera_info"),
        DeclareLaunchArgument("bbox_topic", default_value="/yolov8/bounding_boxes"),
        DeclareLaunchArgument("model_path", default_value=""),
        DeclareLaunchArgument("class_names_yaml", default_value=default_yaml),
        DeclareLaunchArgument("device", default_value="cpu"),
        DeclareLaunchArgument("show_preview", default_value="true"),
        Node(
            package="tennisball_follower",
            executable="yolov8_detector.py",
            name="yolov8_detector",
            output="screen",
            parameters=[{
                "image_topic": LaunchConfiguration("image_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "bbox_topic": LaunchConfiguration("bbox_topic"),
                "model_path": LaunchConfiguration("model_path"),
                "class_names_yaml": LaunchConfiguration("class_names_yaml"),
                "device": LaunchConfiguration("device"),
                "show_preview": LaunchConfiguration("show_preview"),
                "conf_threshold": 0.50,
                "nms_threshold": 0.45,
                "imgsz": 640,
            }],
        ),
    ])
