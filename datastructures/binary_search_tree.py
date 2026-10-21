"""이진 탐색 트리 (Binary Search Tree, BST) 구현체 (보너스 과제 4).

키-값 쌍을 정렬 상태로 유지하며 탐색, 삽입, 삭제 및 범위 조회의 기반이 되는 자료구조입니다.
중위 순회(Inorder) 시 정렬된 키 목록을 획득할 수 있습니다.
"""

from typing import Any, List, Optional, Tuple


class BSTNode:
    """BST 노드 (key, value, left, right)."""

    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key: Any, value: Any):
        self.key: Any = key
        self.value: Any = value
        self.left: Optional["BSTNode"] = None
        self.right: Optional["BSTNode"] = None

    def __repr__(self) -> str:
        return f"BSTNode({self.key!r}: {self.value!r})"


class BinarySearchTree:
    """이진 탐색 트리 구현체."""

    def __init__(self):
        self.root: Optional[BSTNode] = None
        self._size: int = 0

    def insert(self, key: Any, value: Any) -> None:
        """키-값 쌍을 삽입합니다. 이미 존재하는 키는 값을 갱신합니다."""
        def _insert(node: Optional[BSTNode], k: Any, v: Any) -> BSTNode:
            if node is None:
                self._size += 1
                return BSTNode(k, v)
            if k < node.key:
                node.left = _insert(node.left, k, v)
            elif k > node.key:
                node.right = _insert(node.right, k, v)
            else:
                node.value = v
            return node

        self.root = _insert(self.root, key, value)

    def search(self, key: Any) -> Optional[Any]:
        """키에 대응하는 값을 탐색합니다. 없으면 None."""
        curr = self.root
        while curr is not None:
            if key < curr.key:
                curr = curr.left
            elif key > curr.key:
                curr = curr.right
            else:
                return curr.value
        return None

    def contains(self, key: Any) -> bool:
        return self.search(key) is not None

    def delete(self, key: Any) -> bool:
        """키를 찾아 삭제합니다. 성공 시 True, 없으면 False."""
        deleted = False

        def _min_value_node(node: BSTNode) -> BSTNode:
            current = node
            while current.left is not None:
                current = current.left
            return current

        def _delete(node: Optional[BSTNode], k: Any) -> Optional[BSTNode]:
            nonlocal deleted
            if node is None:
                return None
            if k < node.key:
                node.left = _delete(node.left, k)
            elif k > node.key:
                node.right = _delete(node.right, k)
            else:
                deleted = True
                # Case 1 & 2: 0개 또는 1개의 자식
                if node.left is None:
                    return node.right
                elif node.right is None:
                    return node.left
                # Case 3: 2개의 자식 (오른쪽 서브트리의 최솟값으로 대체)
                successor = _min_value_node(node.right)
                node.key = successor.key
                node.value = successor.value
                node.right = _delete(node.right, successor.key)
            return node

        self.root = _delete(self.root, key)
        if deleted:
            self._size -= 1
        return deleted

    def inorder_keys(self) -> List[Any]:
        """중위 순회를 통해 오름차순으로 정렬된 키 목록을 반환합니다."""
        keys: List[Any] = []

        def _inorder(node: Optional[BSTNode]):
            if node is None:
                return
            _inorder(node.left)
            keys.append(node.key)
            _inorder(node.right)

        _inorder(self.root)
        return keys

    def inorder_items(self) -> List[Tuple[Any, Any]]:
        """중위 순회를 통해 오름차순으로 정렬된 (key, value) 목록을 반환합니다."""
        items: List[Tuple[Any, Any]] = []

        def _inorder(node: Optional[BSTNode]):
            if node is None:
                return
            _inorder(node.left)
            items.append((node.key, node.value))
            _inorder(node.right)

        _inorder(self.root)
        return items

    def size(self) -> int:
        return self._size
