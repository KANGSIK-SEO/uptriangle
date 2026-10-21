"""동적 배열 (Dynamic Array) 직접 구현체 (보너스 과제 1).

고정 크기 버퍼와 용량 2배 확장(Amortized O(1)) 메커니즘을 직접 구현하여,
파이썬 내장 list의 크기 관리 및 메모리 재할당 원리를 명확히 보여줍니다.
"""

from typing import Any, Generator, Optional


class DynamicArray:
    """고정 크기 슬롯 배열을 기반으로 크기가 동적으로 증가하는 동적 배열."""

    _INITIAL_CAPACITY: int = 4

    def __init__(self, capacity: int = _INITIAL_CAPACITY):
        self._capacity: int = max(1, capacity)
        self._size: int = 0
        # 파이썬에서 고정 길이 버퍼를 시뮬레이션
        self._array: list = [None] * self._capacity

    def append(self, item: Any) -> None:
        """배열의 끝에 새 원소를 추가합니다. 공간 부족 시 용량을 2배로 확장합니다. Amortized O(1)"""
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        self._array[self._size] = item
        self._size += 1

    def get(self, index: int) -> Any:
        """지정한 인덱스의 요소를 반환합니다. O(1)"""
        self._validate_index(index)
        return self._array[index]

    def set(self, index: int, value: Any) -> None:
        """지정한 인덱스의 요소를 새 값으로 덮어씁니다. O(1)"""
        self._validate_index(index)
        self._array[index] = value

    def pop(self, index: Optional[int] = None) -> Any:
        """인덱스(기본값: 마지막)의 요소를 꺼내고 반환합니다."""
        if self._size == 0:
            raise IndexError("pop from empty dynamic array")
        idx = self._size - 1 if index is None else index
        self._validate_index(idx)

        val = self._array[idx]
        for i in range(idx, self._size - 1):
            self._array[i] = self._array[i + 1]
        self._array[self._size - 1] = None
        self._size -= 1

        # 원소가 1/4 이하로 줄어들면 용량을 반으로 축소 (최소 용량 유지)
        if 0 < self._size <= self._capacity // 4 and self._capacity > self._INITIAL_CAPACITY:
            self._resize(max(self._INITIAL_CAPACITY, self._capacity // 2))

        return val

    def insert(self, index: int, item: Any) -> None:
        """지정한 인덱스 위치에 원소를 삽입하고 기존 원소들을 뒤로 이동시킵니다. O(n)"""
        if index < 0 or index > self._size:
            raise IndexError("Index out of bounds")
        if self._size == self._capacity:
            self._resize(self._capacity * 2)

        for i in range(self._size, index, -1):
            self._array[i] = self._array[i - 1]
        self._array[index] = item
        self._size += 1

    def remove(self, item: Any) -> bool:
        """첫 번째로 일치하는 원소를 찾아 제거합니다. 존재하면 True, 없으면 False. O(n)"""
        for i in range(self._size):
            if self._array[i] == item:
                self.pop(i)
                return True
        return False

    def size(self) -> int:
        """현재 저장된 요소 개수. O(1)"""
        return self._size

    def capacity(self) -> int:
        """현재 할당된 버퍼 용량. O(1)"""
        return self._capacity

    def is_empty(self) -> bool:
        return self._size == 0

    def _resize(self, new_capacity: int) -> None:
        """새로운 용량의 버퍼를 할당하고 기존 요소들을 복사합니다. O(n)"""
        new_array = [None] * new_capacity
        for i in range(self._size):
            new_array[i] = self._array[i]
        self._array = new_array
        self._capacity = new_capacity

    def _validate_index(self, index: int) -> None:
        if index < 0 or index >= self._size:
            raise IndexError(f"Index {index} out of range [0, {self._size})")

    def __len__(self) -> int:
        return self._size

    def __getitem__(self, index: int) -> Any:
        return self.get(index)

    def __setitem__(self, index: int, value: Any) -> None:
        self.set(index, value)

    def __iter__(self) -> Generator[Any, None, None]:
        for i in range(self._size):
            yield self._array[i]

    def to_list(self) -> list:
        return [self._array[i] for i in range(self._size)]
