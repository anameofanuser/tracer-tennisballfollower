import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def launch_setup(context, *args, **kwargs):
    package_share = get_package_share_directory("tennisball_follower")

    profile = LaunchConfiguration("follower_profile").perform(context).strip().lower()
    profile_map = {
        "stable": "follower_params_stable.yaml",
        "demo": "follower_params_demo.yaml",
        "v11": "follower_params_v11.yaml",
        "v11_demo": "follower_params_v11_demo.yaml",
        "v20": "follower_params_v20.yaml",
        "v20_demo": "follower_params_v20_demo.yaml",
    }
    params_name = profile_map.get(profile, "follower_params_stable.yaml")
    params_file = os.path.join(package_share, "config", params_name)

    node = Node(
        package="tennisball_follower",
        executable="tennis_ball_follower.py",
        name="tennis_ball_follower",
        output="screen",
        parameters=[
            params_file,
            {
                "bbox_topic": LaunchConfiguration("bbox_topic"),
                "cmd_vel_topic": LaunchConfiguration("cmd_vel_topic"),
                "camera_info_topic": LaunchConfiguration("camera_info_topic"),
                "debug_topic": "/tennis_ball_follower/debug_text",
                "class_names_yaml": LaunchConfiguration("class_names_yaml"),
            },
        ],
    )
    return [node]


def generate_launch_description():
    package_share = FindPackageShare("tennisball_follower")
    default_yaml = PathJoinSubstitution([package_share, "config", "data.yaml"])

    return LaunchDescription([
        DeclareLaunchArgument("bbox_topic", default_value="/yolov8/bounding_boxes"),
        DeclareLaunchArgument("cmd_vel_topic", default_value="/cmd_vel"),
        DeclareLaunchArgument("camera_info_topic", default_value="/camera/camera_info"),
        DeclareLaunchArgument("class_names_yaml", default_value=default_yaml),
        DeclareLaunchArgument(
            "follower_profile",
            default_value="stable",
            description="stable|demo=v1.0  v11*=v1.1  v20*=v2.0 PD",
        ),
        OpaqueFunction(function=launch_setup),
    ])
