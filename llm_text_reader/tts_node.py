import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from llm_text_reader.speech import create_engine, extract_text, speak_text


class TTSNode(Node):
    def __init__(self) -> None:
        super().__init__("tts_node")
        self.declare_parameter("topic", "llm_output")
        self.declare_parameter("voicevox_url", "http://127.0.0.1:50021")
        self.declare_parameter("speaker_id", 3)
        self.engine = create_engine(
            api_url=self.get_parameter("voicevox_url").value,
            speaker_id=self.get_parameter("speaker_id").value,
        )
        topic = self.get_parameter("topic").value
        self.subscription = self.create_subscription(
            String,
            topic,
            self.listener_callback,
            10,
        )
        self.get_logger().info(f"Listening for text on /{topic}")

    def listener_callback(self, msg: String) -> None:
        text = extract_text(msg.data)
        if text is None:
            self.get_logger().warning("Received an empty message or JSON without string content")
            return

        self.get_logger().info(f"Reading aloud: {text}")
        speak_text(self.engine, text)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = TTSNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
