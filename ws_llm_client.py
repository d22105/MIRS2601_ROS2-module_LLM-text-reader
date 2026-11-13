Pythonimport
asyncio
import websockets
import rclpy
from rclpy.node import Node

class WSLLMClient(Node):
    def __init__(self):
        super().__init__('ws_llm_client')
        self.publisher = self.create_publisher(str, 'llm_output', 10)
        asyncio.ensure_future(self.connect_ws())

    async def connect_ws(self):
        uri = "ws://localhost:8000/llm"
        async with websockets.connect(uri) as websocket:
            async for message in websocket:
                self.publisher.publish(message)

def main():
    rclpy.init()
    node = WSLLMClient()
    loop = asyncio.get_event_loop()
    loop.run_until_complete(asyncio.gather(
        asyncio.ensure_future(node.connect_ws())
    ))
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()