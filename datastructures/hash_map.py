"""체이닝 방식 해시맵 (Separate Chaining Hash Map).

파이썬 내장 dict, set, collections 모듈을 일절 사용하지 않고,
이중 연결 리스트(DoublyLinkedList)를 충돌 해결 체인으로 활용하여 구현한 해시맵입니다.
"""

from typing import Any, List, Optional
from datastructures.doubly_linked_list import DoublyLinkedList, Node


class HashEntry:
    """해시맵 버킷 체인에 저장되는 키-값 쌍 엔트리."""

    __slots__ = ("key", "value")

    def __init__(self, key: str, value: Any):
        self.key: str = key
        self.value: Any = value

    def __repr__(self) -> str:
        return f"HashEntry({self.key!r}, {self.value!r})"


class HashMap:
    """별도 체이닝(Separate Chaining)을 통한 해시맵 구현체.

    - 버킷 테이블: DoublyLinkedList 인스턴스의 고정 길이 배열
    - 해시 함수: DJB2 알고리즘 (문자열 바이트 가중치 연산)
    - 로드 팩터: 0.75 초과 시 버킷 용량을 2배로 확장하고 전체 재해싱(Rehash) 수행
    """

    _INITIAL_CAPACITY: int = 8
    _LOAD_FACTOR_THRESHOLD: float = 0.75

    def __init__(self, capacity: int = _INITIAL_CAPACITY):
        self._capacity: int = max(4, capacity)
        self._buckets: List[DoublyLinkedList] = self._make_buckets(self._capacity)
        self._size: int = 0

    def _make_buckets(self, capacity: int) -> List[DoublyLinkedList]:
        """지정된 크기의 버킷 배열을 생성하고 각 슬롯을 빈 DoublyLinkedList로 초기화합니다."""
        return [DoublyLinkedList() for _ in range(capacity)]

    def _hash(self, key: str) -> int:
        """DJB2 해시 함수 직접 구현.

        문자열의 각 UTF-8 바이트를 순회하며 33배수 누적 및 32비트 비트마스킹을 적용합니다.
        h = ((h << 5) + h) + byte
        """
        h = 5381
        for byte in key.encode("utf-8"):
            h = (((h << 5) + h) + byte) & 0x7FFFFFFF
        return h

    def _bucket_index(self, key: str, capacity: Optional[int] = None) -> int:
        """키에 대응하는 버킷 인덱스를 계산합니다."""
        cap = capacity if capacity is not None else self._capacity
        return self._hash(key) % cap

    def _find_in_bucket(self, bucket: DoublyLinkedList, key: str) -> Optional[Node]:
        """해당 버킷의 연결 리스트에서 key가 일치하는 Node를 탐색합니다."""
        for node in bucket.iter_nodes():
            entry: HashEntry = node.data
            if entry.key == key:
                return node
        return None

    def put(self, key: str, value: Any) -> Optional[Any]:
        """키-값 쌍을 저장합니다.

        이미 키가 존재하면 값을 갱신하고 기존 값을 반환합니다.
        새로운 키인 경우 체인 끝에 추가하고, 로드 팩터(0.75) 초과 시 버킷을 2배 확장합니다.
        """
        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        existing_node = self._find_in_bucket(bucket, key)

        if existing_node is not None:
            old_value = existing_node.data.value
            existing_node.data.value = value
            return old_value

        entry = HashEntry(key, value)
        bucket.insert_back(entry)
        self._size += 1

        # 로드 팩터 검사 및 동적 리사이징 (확장)
        if self._size / self._capacity > self._LOAD_FACTOR_THRESHOLD:
            self._resize()

        return None

    def get(self, key: str) -> Optional[Any]:
        """키에 해당하는 값을 반환합니다. 키가 없으면 None을 반환합니다."""
        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        node = self._find_in_bucket(bucket, key)
        if node is None:
            return None
        return node.data.value

    def remove(self, key: str) -> Optional[Any]:
        """키에 해당하는 엔트리를 삭제하고 저장되어 있던 값을 반환합니다. 없으면 None."""
        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        node = self._find_in_bucket(bucket, key)
        if node is None:
            return None

        entry: HashEntry = bucket.remove_node(node)  # type: ignore[assignment]
        self._size -= 1
        return entry.value

    def contains(self, key: str) -> bool:
        """키가 해시맵에 존재하는지 여부를 O(1) 평균 시간복잡도로 확인합니다."""
        idx = self._bucket_index(key)
        bucket = self._buckets[idx]
        return self._find_in_bucket(bucket, key) is not None

    def keys(self) -> List[str]:
        """저장된 모든 키의 목록을 리스트로 반환합니다."""
        result: List[str] = []
        for bucket in self._buckets:
            for node in bucket.iter_nodes():
                result.append(node.data.key)
        return result

    def size(self) -> int:
        """현재 저장된 키의 총 개수를 반환합니다. O(1)"""
        return self._size

    def capacity(self) -> int:
        """현재 할당된 버킷 배열의 크기를 반환합니다."""
        return self._capacity

    def load_factor(self) -> float:
        """현재 로드 팩터(size / capacity)를 반환합니다."""
        return self._size / self._capacity

    def _resize(self) -> None:
        """버킷 배열 크기를 2배로 확장하고 모든 기존 요소를 재해싱하여 재배치합니다."""
        old_buckets = self._buckets
        new_capacity = self._capacity * 2
        new_buckets = self._make_buckets(new_capacity)

        # 기존 모든 엔트리를 새 버킷 인덱스로 재해싱
        for bucket in old_buckets:
            for node in bucket.iter_nodes():
                entry: HashEntry = node.data
                new_idx = self._bucket_index(entry.key, new_capacity)
                new_buckets[new_idx].insert_back(entry)

        self._buckets = new_buckets
        self._capacity = new_capacity
