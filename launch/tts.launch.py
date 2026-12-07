from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from llm_text_reader.speech import DEFAULT_API_URL


def generate_launch_description() -> LaunchDescription:
    topic = LaunchConfiguration("topic")
    voicevox_url = LaunchConfiguration("voicevox_url")
    speaker_id = LaunchConfiguration("speaker_id")
    return LaunchDescription(
        [
            DeclareLaunchArgument("topic", default_value="llm_output"),
            DeclareLaunchArgument(
                "voicevox_url",
                default_value=DEFAULT_API_URL,
            ),
            DeclareLaunchArgument("speaker_id", default_value="-1"),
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
