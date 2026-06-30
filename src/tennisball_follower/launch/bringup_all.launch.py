from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = FindPackageShare("tennisball_follower")
    webcam_launch = PathJoinSubstitution([package_share, "launch", "webcam.launch.py"])
    detector_launch = PathJoinSubstitution([package_share, "launch", "yolov8_detector.launch.py"])
    follower_launch = PathJoinSubstitution([package_share, "launch", "tennis_ball_follower.launch.py"])

    return LaunchDescription([
        DeclareLaunchArgument("device_index", default_value="2"),
        DeclareLaunchArgument("image_topic", default_value="/camera/image_raw"),
        DeclareLaunchArgument("camera_info_topic", default_value="/camera/camera_info"),
        DeclareLaunchArgument("bbox_topic", default_value="/yolov8/bounding_boxes"),
        DeclareLaunchArgument("cmd_vel_topic", default_value="/cmd_vel"),
        DeclareLaunchArgument("width", default_value="1280"),
        DeclareLaunchArgument("height", default_value="720"),
        DeclareLaunchArgument("fps", default_value="60.0"),
        DeclareLaunchArgument("fourcc", default_value="mjpeg"),
        DeclareLaunchArgument("model_path", default_value=""),
        DeclareLaunchArgument("device", default_value="cpu"),
        DeclareLaunchArgument("show_preview", default_value="true"),
        DeclareLaunchArgument("flip_horizontal", default_value="false"),
        DeclareLaunchArgument(
            "follower_profile",
            default_value="v21_demo",
            description="demo=v1.0  v11_demo  v20_demo  v21_demo(默认)",
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(webcam_launch),
            launch_arguments={
                "device_index": LaunchConfiguration("device_index"),
                "image_topic": LaunchConfiguration("image_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "width": LaunchConfiguration("width"),
                "height": LaunchConfiguration("height"),
                "fps": LaunchConfiguration("fps"),
                "fourcc": LaunchConfiguration("fourcc"),
                "flip_horizontal": LaunchConfiguration("flip_horizontal"),
            }.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(detector_launch),
            launch_arguments={
                "image_topic": LaunchConfiguration("image_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "bbox_topic": LaunchConfiguration("bbox_topic"),
                "model_path": LaunchConfiguration("model_path"),
                "device": LaunchConfiguration("device"),
                "show_preview": LaunchConfiguration("show_preview"),
            }.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(follower_launch),
            launch_arguments={
                "bbox_topic": LaunchConfiguration("bbox_topic"),
                "cmd_vel_topic": LaunchConfiguration("cmd_vel_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "follower_profile": LaunchConfiguration("follower_profile"),
            }.items(),
        ),
    ])
