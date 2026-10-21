"""이진 트리 (Binary Tree) 및 순회 알고리즘 (보너스 과제 3).

힙(완전 이진 트리)의 구조적 바탕이 되는 계층형 트리 자료구조로,
전위(Preorder), 중위(Inorder), 후위(Postorder), 레벨 순회(Level-order)를 제공합니다.
"""

from typing import Any, List, Optional
from datastructures.doubly_linked_list import DoublyLinkedList


class TreeNode:
    """이진 트리 노드."""

    __slots__ = ("val", "left", "right")

    def __init__(self, val: Any):
        self.val: Any = val
        self.left: Optional["TreeNode"] = None
        self.right: Optional["TreeNode"] = None

    def __repr__(self) -> str:
        return f"TreeNode({self.val!r})"


class BinaryTree:
    """이진 트리 및 4대 순회 알고리즘 구현체."""

    def __init__(self, root: Optional[TreeNode] = None):
        self.root: Optional[TreeNode] = root

    def insert_level_order(self, val: Any) -> None:
        """완전 이진 트리 형태로 새 노드를 너비 우선 순서로 삽입합니다."""
        new_node = TreeNode(val)
        if self.root is None:
            self.root = new_node
            return

        # 자체 DoublyLinkedList를 FIFO 큐로 활용
        queue = DoublyLinkedList()
        queue.insert_back(self.root)

        while not queue.is_empty():
            curr: TreeNode = queue.remove_front()
            if curr.left is None:
                curr.left = new_node
                return
            else:
                queue.insert_back(curr.left)

            if curr.right is None:
                curr.right = new_node
                return
            else:
                queue.insert_back(curr.right)

    def preorder(self) -> List[Any]:
        """전위 순회 (Root -> Left -> Right)."""
        result: List[Any] = []

        def _traverse(node: Optional[TreeNode]):
            if node is None:
                return
            result.append(node.val)
            _traverse(node.left)
            _traverse(node.right)

        _traverse(self.root)
        return result

    def inorder(self) -> List[Any]:
        """중위 순회 (Left -> Root -> Right)."""
        result: List[Any] = []

        def _traverse(node: Optional[TreeNode]):
            if node is None:
                return
            _traverse(node.left)
            result.append(node.val)
            _traverse(node.right)

        _traverse(self.root)
        return result

    def postorder(self) -> List[Any]:
        """후위 순회 (Left -> Right -> Root)."""
        result: List[Any] = []

        def _traverse(node: Optional[TreeNode]):
            if node is None:
                return
            _traverse(node.left)
            _traverse(node.right)
            result.append(node.val)

        _traverse(self.root)
        return result

    def level_order(self) -> List[Any]:
        """레벨 순회 / 너비 우선 순회 (BFS)."""
        if self.root is None:
            return []

        result: List[Any] = []
        queue = DoublyLinkedList()
        queue.insert_back(self.root)

        while not queue.is_empty():
            curr: TreeNode = queue.remove_front()
            result.append(curr.val)
            if curr.left is not None:
                queue.insert_back(curr.left)
            if curr.right is not None:
                queue.insert_back(curr.right)

        return result
