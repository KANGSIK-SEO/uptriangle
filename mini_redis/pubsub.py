"""채널 기반 Pub/Sub 브로커 (보너스 과제 5).

이중 연결 리스트(DoublyLinkedList)를 채널별 구독자 목록 및
메시지 버퍼 큐로 재활용하여 발행/구독(Publish/Subscribe) 패턴을 제공합니다.
"""

from typing import Any, List, Optional
from datastructures.doubly_linked_list import DoublyLinkedList
from datastructures.hash_map import HashMap


class Subscriber:
    """구독자 클라이언트 객체."""

    def __init__(self, client_id: str):
        self.client_id: str = client_id
        self.inbox: DoublyLinkedList = DoublyLinkedList()  # 수신 메시지 큐

    def receive(self, channel: str, message: str) -> None:
        """메시지를 수신하여 인박스 큐의 뒤에 삽입합니다."""
        self.inbox.insert_back((channel, message))

    def poll_messages(self) -> List[tuple]:
        """인박스에 누적된 모든 메시지를 순서대로 꺼내옵니다."""
        msgs = []
        while not self.inbox.is_empty():
            msgs.append(self.inbox.remove_front())
        return msgs


class PubSubBroker:
    """채널 기반 메시징 브로커."""

    def __init__(self):
        # channel_name -> DoublyLinkedList of Subscribers
        self._channels: HashMap = HashMap()

    def subscribe(self, channel: str, subscriber: Subscriber) -> int:
        """특정 채널에 구독자를 등록합니다. 해당 채널의 현재 총 구독자 수를 반환합니다."""
        subscribers_list: Optional[DoublyLinkedList] = self._channels.get(channel)
        if subscribers_list is None:
            subscribers_list = DoublyLinkedList()
            self._channels.put(channel, subscribers_list)

        # 중복 구독 방지 검사
        for node in subscribers_list.iter_nodes():
            sub: Subscriber = node.data
            if sub.client_id == subscriber.client_id:
                return subscribers_list.size()

        subscribers_list.insert_back(subscriber)
        return subscribers_list.size()

    def unsubscribe(self, channel: str, client_id: str) -> int:
        """특정 채널에서 구독자를 제거합니다. 남은 구독자 수를 반환합니다."""
        subscribers_list: Optional[DoublyLinkedList] = self._channels.get(channel)
        if subscribers_list is None:
            return 0

        for node in subscribers_list.iter_nodes():
            sub: Subscriber = node.data
            if sub.client_id == client_id:
                subscribers_list.remove_node(node)
                break

        return subscribers_list.size()

    def publish(self, channel: str, message: str) -> int:
        """채널로 메시지를 발행하고 메시지를 수신한 구독자 수를 반환합니다."""
        subscribers_list: Optional[DoublyLinkedList] = self._channels.get(channel)
        if subscribers_list is None or subscribers_list.is_empty():
            return 0

        count = 0
        for node in subscribers_list.iter_nodes():
            sub: Subscriber = node.data
            sub.receive(channel, message)
            count += 1

        return count

    def channel_count(self) -> int:
        return self._channels.size()
