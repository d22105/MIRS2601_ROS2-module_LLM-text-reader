import threading

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from websockets.exceptions import WebSocketException
from websockets.sync.client import connect


class WSLLMClient(Node):
    def __init__(self) -> None:
        super().__init__("ws_llm_client")
        self.declare_parameter("uri", "ws://localhost:8000/llm")
        self.publisher = self.create_publisher(String, "llm_output", 10)
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._receive_messages, daemon=True)
        self._worker.start()

    def _receive_messages(self) -> None:
        uri = self.get_parameter("uri").value
        while not self._stop_event.is_set():
            try:
                with connect(
                    uri,
                    open_timeout=3,
                    close_timeout=2,
                    ping_interval=20,
                    ping_timeout=20,
                ) as websocket:
                    self.get_logger().info(f"Connected to LLM WebSocket: {uri}")
                    while not self._stop_event.is_set():
                        try:
                            message = websocket.recv(timeout=1)
                        except TimeoutError:
                            continue
                        if isinstance(message, str):
                            ros_message = String()
                            ros_message.data = message
                            self.publisher.publish(ros_message)
                        else:
                            self.get_logger().warning("Ignoring non-text WebSocket message")
            except (OSError, TimeoutError, WebSocketException) as error:
                if self._stop_event.is_set():
                    break
                self.get_logger().warning(f"WebSocket disconnected: {error}; retrying in 2 seconds")
                self._stop_event.wait(2)

    def stop(self) -> None:
        self._stop_event.set()
        self._worker.join(timeout=5)
        if self._worker.is_alive():
            self.get_logger().warning("WebSocket worker did not stop within 5 seconds")


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = WSLLMClient()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
