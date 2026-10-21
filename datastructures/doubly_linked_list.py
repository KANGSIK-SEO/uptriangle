"""이중 연결 리스트 (Doubly Linked List).

Mini Redis의 핵심 자료구조로, 다음 두 용도로 재사용됩니다:
1. 해시맵의 충돌 해결 체인 (Separate Chaining)
2. 캐시 메모리 초과 시 가장 오래 참조되지 않은 키를 O(1)로 제거하기 위한 LRU 순서 추적
"""

from typing import Any, Generator, Optional


class Node:
    """이중 연결 리스트의 기본 단위 노드.

    요구 필드:
        - prev: 이전 노드를 가리키는 참조 (없으면 None)
        - next: 다음 노드를 가리키는 참조 (없으면 None)
        - data: 노드가 보관하는 데이터 객체
    """

    __slots__ = ("prev", "next", "data")

    def __init__(self, data: Any):
        self.prev: Optional["Node"] = None
        self.next: Optional["Node"] = None
        self.data: Any = data

    def __repr__(self) -> str:
        return f"Node({self.data!r})"


class DoublyLinkedList:
    """헤드/테일 센티넬(Sentinel/Dummy) 노드를 둔 이중 연결 리스트.

    센티넬 노드를 사용함으로써 노드가 비어있을 때나 양 끝에서 노드를 추가/삭제할 때
    복잡한 엣지 케이스 분기를 없애고 모든 삽입/삭제/이동 연산을 정확히 O(1)로 보장합니다.
    """

    def __init__(self):
        self._head: Node = Node(None)  # 시작 더미 센티넬
        self._tail: Node = Node(None)  # 끝 더미 센티넬
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size: int = 0

    def insert_front(self, data: Any) -> Node:
        """리스트의 맨 앞(head 바로 다음)에 새 노드를 삽입합니다. O(1)"""
        node = Node(data)
        self._link_after(self._head, node)
        self._size += 1
        return node

    def insert_back(self, data: Any) -> Node:
        """리스트의 맨 뒤(tail 바로 이전)에 새 노드를 삽입합니다. O(1)"""
        node = Node(data)
        self._link_after(self._tail.prev, node)  # type: ignore[arg-type]
        self._size += 1
        return node

    def remove_front(self) -> Optional[Any]:
        """리스트의 맨 앞 유효 노드를 제거하고 데이터를 반환합니다. 비어있으면 None. O(1)"""
        if self._size == 0:
            return None
        node = self._head.next
        return self.remove_node(node)

    def remove_back(self) -> Optional[Any]:
        """리스트의 맨 뒤 유효 노드를 제거하고 데이터를 반환합니다. 비어있으면 None. O(1)"""
        if self._size == 0:
            return None
        node = self._tail.prev
        return self.remove_node(node)

    def remove_node(self, node: Node) -> Optional[Any]:
        """주어진 특정 노드를 리스트에서 O(1)로 제거하고 노드의 data를 반환합니다.

        센티넬 노드는 제거할 수 없습니다.
        """
        if node is None or node is self._head or node is self._tail:
            return None

        prev_node = node.prev
        next_node = node.next

        if prev_node is not None:
            prev_node.next = next_node
        if next_node is not None:
            next_node.prev = prev_node

        data = node.data
        node.prev = None
        node.next = None
        self._size -= 1
        return data

    def move_to_front(self, node: Node) -> Node:
        """기존 노드를 맨 앞(최근 사용 위치)으로 O(1)에 이동시킵니다.

        새 노드를 생성하지 않고 기존 포인터만 재연결하므로, 외부에서
        해당 노드를 참조하고 있던 포인터가 무효화되지 않습니다.
        """
        if node is None or node is self._head or node is self._tail:
            return node
        if self._head.next is node:
            return node  # 이미 맨 앞에 있음

        # 기존 위치에서 언링크
        prev_node = node.prev
        next_node = node.next
        if prev_node is not None:
            prev_node.next = next_node
        if next_node is not None:
            next_node.prev = prev_node

        # head 바로 뒤로 삽입
        self._link_after(self._head, node)
        return node

    def front_node(self) -> Optional[Node]:
        """맨 앞 유효 노드를 반환합니다. 비어있으면 None."""
        return self._head.next if self._size > 0 else None

    def back_node(self) -> Optional[Node]:
        """맨 뒤 유효 노드를 반환합니다. 비어있으면 None."""
        return self._tail.prev if self._size > 0 else None

    def size(self) -> int:
        """현재 리스트에 저장된 유효 노드 개수를 반환합니다. O(1)"""
        return self._size

    def is_empty(self) -> bool:
        """리스트가 비어있는지 여부를 반환합니다. O(1)"""
        return self._size == 0

    def iter_nodes(self) -> Generator[Node, None, None]:
        """헤드부터 테일까지 유효 노드를 순회하는 제너레이터입니다."""
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            nxt = curr.next
            yield curr
            curr = nxt

    def __iter__(self) -> Generator[Any, None, None]:
        """노드의 data를 순서대로 순회합니다."""
        for node in self.iter_nodes():
            yield node.data

    def to_list(self) -> list:
        """리스트의 모든 데이터를 파이썬 일반 리스트로 반환합니다 (테스트/디버깅용)."""
        return list(self)

    def _link_after(self, anchor: Node, node: Node) -> None:
        """anchor 노드 바로 뒤에 node를 연결하는 내부 헬퍼 메서드."""
        nxt = anchor.next
        anchor.next = node
        node.prev = anchor
        node.next = nxt
        if nxt is not None:
            nxt.prev = node
