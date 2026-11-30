from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    topic = LaunchConfiguration("topic")
    return LaunchDescription(
        [
            DeclareLaunchArgument("topic", default_value="llm_output"),
            Node(
                package="llm_text_reader",
                executable="tts-node",
                name="tts_node",
                output="screen",
                parameters=[{"topic": topic}],
            ),
        ]
    )
