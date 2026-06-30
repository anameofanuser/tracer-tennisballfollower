from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("device_index", default_value="2"),
        DeclareLaunchArgument("image_topic", default_value="/camera/image_raw"),
        DeclareLaunchArgument("camera_info_topic", default_value="/camera/camera_info"),
        DeclareLaunchArgument("width", default_value="1280"),
        DeclareLaunchArgument("height", default_value="720"),
        DeclareLaunchArgument("fps", default_value="60.0"),
        DeclareLaunchArgument("fourcc", default_value="mjpeg"),
        DeclareLaunchArgument("flip_horizontal", default_value="false"),
        Node(
            package="tennisball_follower",
            executable="webcam_publisher.py",
            name="webcam_publisher",
            output="screen",
            parameters=[{
                "device_index": LaunchConfiguration("device_index"),
                "image_topic": LaunchConfiguration("image_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "width": LaunchConfiguration("width"),
                "height": LaunchConfiguration("height"),
                "fps": LaunchConfiguration("fps"),
                "fourcc": LaunchConfiguration("fourcc"),
                "flip_horizontal": LaunchConfiguration("flip_horizontal"),
            }],
        ),
    ])
