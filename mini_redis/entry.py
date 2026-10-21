"""Mini Redis 캐시 엔트리 정의."""

from typing import Optional
from datastructures.doubly_linked_list import Node


class RedisEntry:
    """Mini Redis에 저장되는 각 키의 레코드.

    lru_node는 DoublyLinkedList 상의 해당 키 노드를 직접 참조하여,
    키 조회 시 O(1) 시간복잡도로 LRU 리스트의 맨 앞으로 이동시킬 수 있도록 합니다.
    """

    __slots__ = ("key", "value", "lru_node", "expire_at", "expire_version")

    def __init__(self, key: str, value: str, lru_node: Node):
        self.key: str = key
        self.value: str = value
        self.lru_node: Node = lru_node
        self.expire_at: Optional[float] = None
        self.expire_version: int = 0  # 덮어쓰기나 재설정 시 stale heap 아이템 구별용 버전

    def __repr__(self) -> str:
        return f"RedisEntry(key={self.key!r}, value={self.value!r}, expire_at={self.expire_at})"
