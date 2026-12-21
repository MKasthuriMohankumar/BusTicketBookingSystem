# My own data structures: Stack, Queue (linked list), MinHeap and merge sort.


class Stack:
    """Last in, first out. Used to undo seat picks and to roll back a failed booking."""

    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)      # add on top: O(1)

    def pop(self):
        if self.is_empty():
            raise ValueError("Nothing to undo")
        return self.items.pop()      # take from the top: O(1)

    def is_empty(self):
        return len(self.items) == 0


class Node:
    """One box in the linked list: a value and a link to the next box."""

    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """First in, first out, built on a linked list. Used for the waiting list and for BFS."""

    def __init__(self):
        self.head = None     # front: the next one to leave
        self.tail = None     # back: the last one to join
        self.count = 0

    def enqueue(self, value):        # join at the back: O(1)
        node = Node(value)
        if self.head is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self.count += 1

    def dequeue(self):               # leave from the front: O(1)
        if self.head is None:
            raise ValueError("The queue is empty")
        value = self.head.value
        self.head = self.head.next
        if self.head is None:        # the queue is now empty
            self.tail = None
        self.count -= 1
        return value

    def is_empty(self):
        return self.head is None

    def size(self):
        return self.count

    def to_list(self):               # O(n)
        values = []
        node = self.head
        while node is not None:
            values.append(node.value)
            node = node.next
        return values

    def remove(self, value):         # remove from anywhere: O(n)
        previous = None
        node = self.head
        while node is not None:
            if node.value == value:
                if previous is None:
                    self.head = node.next        # it was the first node
                else:
                    previous.next = node.next    # skip over it
                if node == self.tail:
                    self.tail = previous         # it was the last node
                self.count -= 1
                return
            previous = node
            node = node.next
        raise ValueError("Not in the queue")


class MinHeap:
    """Always gives back the item with the smallest priority first.
    Stored in a list: the parent of position i is (i - 1) // 2,
    and its children are 2 * i + 1 and 2 * i + 2."""

    def __init__(self):
        self.items = []      # each item is a pair: (priority, value)

    def push(self, priority, value):     # O(log n)
        self.items.append((priority, value))
        i = len(self.items) - 1
        while i > 0:                     # move up while smaller than the parent
            parent = (i - 1) // 2
            if self.items[i][0] < self.items[parent][0]:
                self.items[i], self.items[parent] = self.items[parent], self.items[i]
                i = parent
            else:
                break

    def pop(self):                       # O(log n)
        if self.is_empty():
            raise ValueError("The heap is empty")
        smallest = self.items[0]
        last = self.items.pop()
        if not self.is_empty():
            self.items[0] = last
            i = 0
            while True:                  # move down to the smaller child
                left = 2 * i + 1
                right = 2 * i + 2
                small = i
                if left < len(self.items) and self.items[left][0] < self.items[small][0]:
                    small = left
                if right < len(self.items) and self.items[right][0] < self.items[small][0]:
                    small = right
                if small == i:
                    break
                self.items[i], self.items[small] = self.items[small], self.items[i]
                i = small
        return smallest                  # a pair: (priority, value)

    def is_empty(self):
        return len(self.items) == 0


def merge_sort(items, key):
    """Returns a new sorted list: O(n log n).
    key is a function that gives the value to compare, for example the fare."""
    if len(items) <= 1:
        return items[:]
    middle = len(items) // 2
    left = merge_sort(items[:middle], key)
    right = merge_sort(items[middle:], key)

    result = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):    # <= keeps equal items in their old order
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result
