import rclpy
from rclpy.node import Node

from llm_text_reader.speech import VoicevoxEngine, create_engine, read_text_file, speak_text


class TextFileReaderNode(Node):
    def __init__(self) -> None:
        super().__init__("txt_reader")
        self.declare_parameter("file_path", "sample.txt")
        self.declare_parameter("rate", 180)
        self.declare_parameter("volume", 1.0)
        self.declare_parameter("voicevox_url", "http://127.0.0.1:50021")
        self.declare_parameter("speaker_id", 3)
        self.engine: VoicevoxEngine | None = None

    def read_and_speak(self) -> None:
        file_path = self.get_parameter("file_path").value
        text = read_text_file(file_path)
        self.get_logger().info(f"Reading file: {file_path}")
        engine = create_engine(
            rate=self.get_parameter("rate").value,
            volume=self.get_parameter("volume").value,
            api_url=self.get_parameter("voicevox_url").value,
            speaker_id=self.get_parameter("speaker_id").value,
        )
        self.engine = engine
        speak_text(engine, text)


def main(args: list[str] | None = None) -> int:
    rclpy.init(args=args)
    node = TextFileReaderNode()
    try:
        node.read_and_speak()
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, ValueError) as error:
        node.get_logger().fatal(str(error))
        return 1
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0
