"""최소 힙 (Min-Heap).

Mini Redis에서 TTL(만료 시각) 관리를 위해 만료 시간이 가장 임박한 키를
O(1) 시간에 확인하고 O(log n) 시간에 꺼낼 수 있도록 지원하는 우선순위 큐 자료구조입니다.
"""

from typing import Any, List, Optional


class MinHeap:
    """완전 이진 트리(Complete Binary Tree)를 배열로 표현한 최소 힙 구현체.

    요소는 기본적으로 (expire_at, key) 또는 (expire_at, key, version)과 같이
    비교 연산(<)이 가능한 튜플/객체를 다룹니다.
    """

    def __init__(self):
        self._items: List[Any] = []

    def push(self, item: Any) -> None:
        """새 요소를 힙에 삽입하고 상향 힙화(_heapify_up)로 힙 성질을 유지합니다. O(log n)"""
        self._items.append(item)
        self._heapify_up(len(self._items) - 1)

    def pop(self) -> Optional[Any]:
        """최솟값(루트 노드)을 제거하고 반환합니다. 비어있으면 None. O(log n)"""
        n = len(self._items)
        if n == 0:
            return None
        if n == 1:
            return self._items.pop()

        root = self._items[0]
        # 맨 끝 요소를 루트로 올린 뒤 하향 힙화(_heapify_down)
        self._items[0] = self._items.pop()
        self._heapify_down(0)
        return root

    def peek(self) -> Optional[Any]:
        """최솟값(루트 노드)을 확인만 하고 제거하지 않습니다. 비어있으면 None. O(1)"""
        if len(self._items) == 0:
            return None
        return self._items[0]

    def size(self) -> int:
        """현재 힙에 저장된 요소의 총 개수를 반환합니다. O(1)"""
        return len(self._items)

    def is_empty(self) -> bool:
        """힙이 비어있는지 여부를 반환합니다. O(1)"""
        return len(self._items) == 0

    def _heapify_up(self, index: int) -> None:
        """삽입된 노드를 부모와 비교하며 루트 방향으로 거슬러 올라갑니다.

        부모 노드 인덱스: (index - 1) // 2
        """
        while index > 0:
            parent_idx = (index - 1) // 2
            if self._items[index] < self._items[parent_idx]:
                self._items[index], self._items[parent_idx] = (
                    self._items[parent_idx],
                    self._items[index],
                )
                index = parent_idx
            else:
                break

    def _heapify_down(self, index: int) -> None:
        """루트에서 내려온 노드를 자식 중 더 작은 값과 교환하며 리프 방향으로 내려갑니다.

        왼쪽 자식 인덱스: index * 2 + 1
        오른쪽 자식 인덱스: index * 2 + 2
        """
        size = len(self._items)
        while True:
            left_child_idx = index * 2 + 1
            right_child_idx = index * 2 + 2
            smallest_idx = index

            if left_child_idx < size and self._items[left_child_idx] < self._items[smallest_idx]:
                smallest_idx = left_child_idx

            if right_child_idx < size and self._items[right_child_idx] < self._items[smallest_idx]:
                smallest_idx = right_child_idx

            if smallest_idx == index:
                break

            self._items[index], self._items[smallest_idx] = (
                self._items[smallest_idx],
                self._items[index],
            )
            index = smallest_idx
