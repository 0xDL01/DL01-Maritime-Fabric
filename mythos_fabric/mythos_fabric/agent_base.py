from typing import List, Any
from .bus import global_bus


class Agent:
    def __init__(self, name: str, subscribed_topics: List[str]) -> None:
        self.name = name
        self.subscribed_topics = subscribed_topics

    def start(self) -> None:
        for topic in self.subscribed_topics:
            global_bus.subscribe(topic, self._on_message)

    def _on_message(self, topic: str, payload: Any) -> None:
        self.handle_message(topic, payload)

    def handle_message(self, topic: str, payload: Any) -> None:
        raise NotImplementedError

    def publish(self, topic: str, payload: Any) -> None:
        global_bus.publish(topic, payload)
