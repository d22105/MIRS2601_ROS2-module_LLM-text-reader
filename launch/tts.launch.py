from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    topic = LaunchConfiguration("topic")
    voicevox_url = LaunchConfiguration("voicevox_url")
    speaker_id = LaunchConfiguration("speaker_id")
    return LaunchDescription(
        [
            DeclareLaunchArgument("topic", default_value="llm_output"),
            DeclareLaunchArgument(
                "voicevox_url",
                default_value="http://127.0.0.1:50021",
            ),
            DeclareLaunchArgument("speaker_id", default_value="3"),
            Node(
                package="llm_text_reader",
                executable="tts-node",
                name="tts_node",
                output="screen",
                parameters=[
                    {
                        "topic": topic,
                        "voicevox_url": voicevox_url,
                        "speaker_id": speaker_id,
                    }
                ],
            ),
        ]
    )
