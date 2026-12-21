import heapq
import random

import pytest

from data_structures import MinHeap, Queue, Stack, merge_sort


# --- merge sort ---

def test_merge_sort_matches_sorted_and_is_stable():
    rng = random.Random(1)
    items = [(rng.randint(0, 9), i) for i in range(200)]     # many equal keys
    assert merge_sort(items, key=lambda item: item[0]) == sorted(items, key=lambda item: item[0])


@pytest.mark.parametrize("items", [[], [1]])
def test_merge_sort_returns_a_copy(items):
    result = merge_sort(items, key=lambda item: item)
    assert result == items and result is not items


# --- Stack ---

def test_stack_is_last_in_first_out():
    stack = Stack()
    for item in "ABC":
        stack.push(item)
    assert (stack.peek(), len(stack), stack.to_list()) == ("C", 3, ["A", "B", "C"])
    assert [stack.pop() for _ in range(3)] == ["C", "B", "A"]
    assert stack.is_empty()


# --- Queue ---

def make_queue(values):
    queue = Queue()
    for value in values:
        queue.enqueue(value)
    return queue


def state(queue):
    # The values, the size, and the values at head and tail (None if there is no node).
    head, tail = queue._head, queue._tail
    return list(queue), len(queue), head and head.value, tail and tail.value


def test_queue_is_first_in_first_out():
    queue = make_queue("ABC")
    assert (queue.peek(), len(queue)) == ("A", 3)
    assert [queue.dequeue() for _ in range(3)] == ["A", "B", "C"]


def test_queue_can_be_emptied_and_reused():
    queue = make_queue("A")
    assert queue._head is queue._tail
    queue.dequeue()
    assert queue.is_empty() and state(queue) == ([], 0, None, None)
    queue.enqueue("B")
    assert state(queue) == (["B"], 1, "B", "B")


@pytest.mark.parametrize("values, remove, expected", [
    ("ABC", "A", (["B", "C", "D"], 3, "B", "D")),    # head
    ("ABC", "B", (["A", "C", "D"], 3, "A", "D")),    # middle
    ("ABC", "C", (["A", "B", "D"], 3, "A", "D")),    # tail
    ("A", "A", (["D"], 1, "D", "D")),                # the only item
    ("ABA", "A", (["B", "A", "D"], 3, "B", "D")),    # only the first match
])
def test_queue_remove_keeps_head_and_tail_right(values, remove, expected):
    queue = make_queue(values)
    queue.remove(remove)
    queue.enqueue("D")                               # would be lost if tail were wrong
    assert state(queue) == expected


def test_queue_remove_missing_value_changes_nothing():
    queue = make_queue("AB")
    with pytest.raises(ValueError):
        queue.remove("Z")
    assert state(queue) == (["A", "B"], 2, "A", "B")


# --- MinHeap ---

def make_heap(values, key=lambda value: value):
    heap = MinHeap(key)
    for value in values:
        heap.push(value)
    return heap


def is_valid_heap(heap):
    keys = [heap._key(item) for item in heap._items]
    return all(keys[(i - 1) // 2] <= keys[i] for i in range(1, len(keys)))


@pytest.mark.parametrize("values", [[5], [2, 1], [650, 120, 800, 400, 750], [2, 1, 2, 1, 2]])
def test_heap_pops_in_sorted_order(values):
    heap = make_heap(values)
    assert (heap.peek(), len(heap)) == (min(values), len(values))
    assert [heap.pop() for _ in values] == sorted(values)
    assert heap.is_empty()


def test_heap_matches_heapq_and_keeps_the_heap_property():
    rng = random.Random(11)                          # fixed seed, so a failure can be repeated
    for _ in range(200):
        ours, theirs = make_heap([]), []
        for _ in range(60):
            if theirs and rng.random() < 0.4:
                assert ours.pop() == heapq.heappop(theirs)
            else:
                number = rng.randint(0, 20)          # a small range, so equal keys are common
                ours.push(number)
                heapq.heappush(theirs, number)
            assert len(ours) == len(theirs) and is_valid_heap(ours)


@pytest.mark.parametrize("method", [Stack().pop, Stack().peek, Queue().dequeue, Queue().peek,
                                    make_heap([]).pop, make_heap([]).peek])
def test_taking_from_an_empty_structure_is_an_error(method):
    with pytest.raises(IndexError, match="empty"):
        method()
