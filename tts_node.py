Pythonimport
rclpy
from rclpy.node import Node
import json
import pyttsx3  # オフラインTTSライブラリ

class TTSNode(Node):
    def __init__(self):
        super().__init__('tts_node')
        self.engine = pyttsx3.init()
        self.subscription = self.create_subscription(
            str,  # JSON文字列を受け取る
            'llm_output',
            self.listener_callback,
            10
        )

    def listener_callback(self, msg):
        try:
            data = json.loads(msg.data)
            text = data.get("content", "")
            self.get_logger().info(f"読み上げ: {text}")
            self.engine.say(text)
            self.engine.runAndWait()
        except json.JSONDecodeError:
            self.get_logger().error("JSONの解析に失敗しました")

def main():
    rclpy.init()
    node = TTSNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()