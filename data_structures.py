"""Hand-built data structures and merge sort. Nothing here knows about buses."""


def merge(left, right, key):
    # Both lists are already sorted by key, so the smallest item left is at left[i] or right[j].
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):    # <= not <: ties keep their order (stable)
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    return merged + left[i:] + right[j:]     # one of these is empty


def merge_sort(items, key):
    # O(n log n): about log n levels of halving, and O(n) merging on each. Always returns a new list.
    if len(items) <= 1:
        return items[:]
    mid = len(items) // 2
    return merge(merge_sort(items[:mid], key), merge_sort(items[mid:], key), key)


class Stack:
    """Last in, first out. The top is the END of the list, so nothing shifts: push and pop are O(1)."""

    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)     # O(1) amortised: now and then the list has to grow

    def pop(self):
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack")
        return self._items.pop()

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty stack")
        return self._items[-1]

    def is_empty(self):
        return not self._items

    def __len__(self):
        return len(self._items)

    def to_list(self):
        return self._items[:]        # oldest first; a copy, so the caller can't change the stack


class Node:
    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """First in, first out, on a singly linked list: join at the tail, leave from the head, both O(1).

    A list would need pop(0), which shifts every item: O(n).
    """

    def __init__(self):
        self._head = self._tail = None       # both None when empty
        self._size = 0

    def enqueue(self, value):
        node = Node(value)
        if self.is_empty():
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def dequeue(self):
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty queue")
        value = self._head.value
        self._head = self._head.next
        if self._head is None:
            self._tail = None        # that was the last item
        self._size -= 1
        return value

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty queue")
        return self._head.value

    def is_empty(self):
        return self._head is None

    def __len__(self):
        return self._size            # stored, because counting would walk every node

    def __iter__(self):
        node = self._head
        while node is not None:
            yield node.value
            node = node.next

    def remove(self, value):
        # First match, O(n). Nodes have no backward pointer, so remember the previous one.
        previous, node = None, self._head
        while node is not None and node.value != value:
            previous, node = node, node.next
        if node is None:
            raise ValueError(f"{value} is not in the queue")
        if previous is None:
            self._head = node.next
        else:
            previous.next = node.next
        if node is self._tail:
            self._tail = previous
        self._size -= 1


class MinHeap:
    """Always gives the item with the smallest key: push and pop O(log n), peek O(1).

    A complete binary tree in a list: the parent of i is (i - 1) // 2, its children are 2i + 1 and 2i + 2.
    No child is smaller than its parent, so the smallest item is at index 0.
    """

    def __init__(self, key):
        self._items = []
        self._key = key

    def push(self, item):
        self._items.append(item)
        self._sift_up(len(self._items) - 1)

    def pop(self):
        if self.is_empty():
            raise IndexError("Cannot pop from an empty heap")
        smallest = self._items[0]
        last = self._items.pop()     # take from the end, so nothing shifts
        if self._items:
            self._items[0] = last
            self._sift_down(0)
        return smallest

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty heap")
        return self._items[0]

    def is_empty(self):
        return not self._items

    def __len__(self):
        return len(self._items)

    def _less(self, i, j):
        return self._key(self._items[i]) < self._key(self._items[j])

    def _swap(self, i, j):
        self._items[i], self._items[j] = self._items[j], self._items[i]

    def _sift_up(self, i):
        while i > 0 and self._less(i, (i - 1) // 2):     # one level per swap: O(log n)
            self._swap(i, (i - 1) // 2)
            i = (i - 1) // 2

    def _sift_down(self, i):
        while True:
            smallest = i
            for child in (2 * i + 1, 2 * i + 2):
                if child < len(self._items) and self._less(child, smallest):
                    smallest = child
            if smallest == i:
                return
            self._swap(i, smallest)  # the smaller child moves up: it becomes the other's parent
            i = smallest
