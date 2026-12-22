# Tests. Run with: py test_project.py

import contextlib
import io
import random
from datetime import datetime, timedelta
from data_structures import Stack, Queue, MinHeap, merge_sort
from models import Passenger, Bus
from booking_system import BookingSystem

FUTURE = "20-12-2099"


def raises_error(function, *args):
    """True if calling function(*args) raises a ValueError."""
    try:
        function(*args)
    except ValueError:
        return True
    return False


def make_bus(number, source="Chennai", destination="Madurai", time="21:00", fare=650, rows=2, seats=2,
             bus_type="Non-AC"):
    return Bus(number, source, destination, FUTURE, time, fare, rows, seats, bus_type)


def asha():
    return Passenger("Asha", 18, "Female", "9686525475", False)


def hari():
    return Passenger("Hari", 30, "male", "9123456780", False)


# ---------- Data structures ----------

def test_stack():
    stack = Stack()
    for item in ["A", "B", "C"]:
        stack.push(item)
    assert [stack.pop(), stack.pop(), stack.pop()] == ["C", "B", "A"]
    assert raises_error(stack.pop)


def test_queue():
    queue = Queue()
    for item in ["A", "B", "C"]:
        queue.enqueue(item)
    assert queue.dequeue() == "A"                # first in, first out
    queue.remove("C")                            # remove the tail
    queue.enqueue("D")                           # still works, so tail was updated
    assert queue.to_list() == ["B", "D"]
    assert queue.dequeue() == "B" and queue.dequeue() == "D"
    assert queue.is_empty() and queue.tail is None
    assert raises_error(queue.dequeue)


def test_heap_gives_smallest_first():
    numbers = [random.randint(0, 50) for i in range(200)]
    heap = MinHeap()
    for n in numbers:
        heap.push(n, n)
    result = []
    while not heap.is_empty():
        result.append(heap.pop()[0])
    assert result == sorted(numbers)


def test_merge_sort():
    numbers = [random.randint(0, 50) for i in range(200)]
    assert merge_sort(numbers, lambda n: n) == sorted(numbers)
    assert merge_sort([], lambda n: n) == []
    pairs = [(2, "a"), (1, "b"), (2, "c")]       # equal keys keep their order (stable)
    assert merge_sort(pairs, lambda p: p[0]) == [(1, "b"), (2, "a"), (2, "c")]


# ---------- Passenger and Bus ----------

def test_passenger_checks():
    assert hari().gender == "Male"
    assert raises_error(Passenger, "  ", 20, "Male", "9123456780", False)
    assert raises_error(Passenger, "Ravi", 0, "Male", "9123456780", False)
    assert raises_error(Passenger, "Ravi", 20, "M", "9123456780", False)
    assert raises_error(Passenger, "Ravi", 20, "Male", "98abc65475", False)


def test_bus_checks():
    assert raises_error(Bus, "TN01", "Chennai", "chennai", FUTURE, "21:00", 650, 2, 2, "AC")
    assert raises_error(Bus, "TN01", "Chennai", "Madurai", "31-02-2099", "21:00", 650, 2, 2, "AC")
    assert raises_error(Bus, "TN01", "Chennai", "Madurai", FUTURE, "25:00", 650, 2, 2, "AC")
    assert raises_error(Bus, "TN01", "Chennai", "Madurai", FUTURE, "21:00", 650, 2, 30, "AC")
    assert raises_error(Bus, "TN01", "Chennai", "Madurai", FUTURE, "21:00", 650, 2, 2, "Sleeper")
    assert make_bus("TN01", bus_type="ac").bus_type == "AC"
    assert make_bus("TN01", bus_type=" NON-AC ").bus_type == "Non-AC"


def test_seats():
    bus = make_bus("TN01", rows=12, seats=4)
    assert bus.seat_to_index(" 3b ") == (2, 1)
    assert bus.index_to_seat(11, 3) == "12D"
    assert bus.book_seat("1a", "Female") == "1A"
    assert raises_error(bus.book_seat, "1A", "Male")     # already booked
    for bad in ["", "A", "B3", "0A", "13A", "1E"]:
        assert raises_error(bus.seat_to_index, bad)
    bus.free_seat("1A")
    assert bus.is_free("1A") and bus.free_seats == 48


# ---------- Searching ----------

def test_search_sorts_by_time_and_fare():
    system = BookingSystem()
    system.add_bus(make_bus("TN01", time="21:00", fare=650))
    system.add_bus(make_bus("TN02", time="06:30", fare=800))
    system.add_bus(make_bus("TN03", time="23:00", fare=650))
    system.add_bus(make_bus("TN04", destination="Salem"))
    by_time = [bus.number for bus in system.search("chennai", " MADURAI ", FUTURE, "time")]
    by_fare = [bus.number for bus in system.search("Chennai", "Madurai", FUTURE, "fare")]
    assert by_time == ["TN02", "TN01", "TN03"]
    assert by_fare == ["TN01", "TN03", "TN02"]   # same fare: earlier bus first
    assert system.search("Madurai", "Chennai", FUTURE, "time") == []
    assert raises_error(system.add_bus, make_bus("tn01"))      # duplicate number


def test_cheapest_buses():
    system = BookingSystem()
    for number, fare in [("TN01", 650), ("TN02", 120), ("TN03", 800), ("TN04", 300)]:
        system.add_bus(make_bus(number, fare=fare))
    assert [bus.number for bus in system.cheapest_buses(2)] == ["TN02", "TN04"]
    assert len(system.cheapest_buses(10)) == 4


# ---------- Booking, payment and cancelling ----------

def test_booking_is_all_or_nothing():
    system = BookingSystem()
    bus = make_bus("TN01")
    system.add_bus(bus)
    system.book(bus, ["1B"], [hari()])           # someone takes 1B
    assert raises_error(system.book, bus, ["1A", "1B"], [asha(), hari()])
    assert bus.is_free("1A")                     # 1A was given back
    assert bus.free_seats == 3


def test_payment():
    system = BookingSystem()
    bus = make_bus("TN01")
    system.add_bus(bus)
    booking = system.book(bus, ["1A", "1B"], [asha(), hari()])
    assert booking.status == "PENDING_PAYMENT" and bus.free_seats == 2
    payment = system.pay(booking.id, "upi", True)
    assert payment.method == "UPI" and payment.amount == 1300
    assert booking.status == "CONFIRMED"
    assert raises_error(system.pay, booking.id, "UPI", True)   # can't pay twice

    failed = system.book(bus, ["2A"], [asha()])
    system.pay(failed.id, "Card", False)
    assert failed.status == "PAYMENT_FAILED" and bus.is_free("2A")
    assert raises_error(system.pay, system.book(bus, ["2A"], [asha()]).id, "Cash", True)


def test_refunds():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=2)
    system.add_bus(bus)
    for hours, expected in [(48, 1300), (10, 650), (3, 0)]:
        bus.departure = datetime.now() + timedelta(hours=hours)
        booking = system.book(bus, ["2A", "2B"], [asha(), hari()])   # row 2: row 1 is priority on 3 rows
        system.pay(booking.id, "UPI", True)
        assert system.cancel_booking(booking.id) == expected
        assert booking.status == "CANCELLED" and bus.free_seats == 6
    assert raises_error(system.cancel_booking, booking.id)     # already cancelled


def test_gst():
    system = BookingSystem()
    ac = make_bus("TN01", bus_type="AC")
    non_ac = make_bus("TN02", bus_type="Non-AC")
    system.add_bus(ac)
    system.add_bus(non_ac)

    booking = system.book(ac, ["1A"], [asha()])
    assert booking.tickets[0].gst == 32.5                      # 5% of 650
    assert booking.total_gst() == 32.5 and booking.total_fare() == 682.5
    payment = system.pay(booking.id, "UPI", True)
    assert payment.amount == 682.5                             # payment includes GST
    assert system.cancel_booking(booking.id) == 682.5          # 100% refund includes GST

    plain = system.book(non_ac, ["1A"], [hari()])
    assert plain.tickets[0].gst == 0 and plain.total_fare() == 650


def test_cancel_one_ticket():
    system = BookingSystem()
    bus = make_bus("TN01")
    system.add_bus(bus)
    booking = system.book(bus, ["1A", "1B"], [asha(), hari()])
    first, second = booking.tickets
    assert raises_error(system.cancel_ticket, first.id)        # not paid yet
    system.pay(booking.id, "UPI", True)
    system.cancel_ticket(first.id)
    assert first.refund == 650 and booking.status == "CONFIRMED"
    assert raises_error(system.cancel_ticket, first.id)        # already cancelled
    system.cancel_ticket(second.id)
    assert booking.status == "CANCELLED"                       # last ticket cancels the booking


def test_my_bookings():
    system = BookingSystem()
    bus = make_bus("TN01")
    system.add_bus(bus)
    older = system.book(bus, ["1A"], [asha()])
    newer = system.book(bus, ["1B"], [asha()])
    assert system.my_bookings(" 9686525475 ") == [newer, older]
    assert system.my_bookings("9999999999") == []


def test_waiting_list():
    system = BookingSystem()
    bus = make_bus("TN01", rows=1, seats=2)
    system.add_bus(bus)
    one = Passenger("Wait One", 25, "Other", "9000000101", False)
    two = Passenger("Wait Two", 26, "Female", "9000000102", False)
    assert raises_error(system.join_waiting_list, bus, one)    # bus isn't full yet

    booking = system.book(bus, ["1A", "1B"], [asha(), hari()])
    system.pay(booking.id, "UPI", True)
    assert system.join_waiting_list(bus, one) == 1
    assert system.join_waiting_list(bus, two) == 2
    assert raises_error(system.join_waiting_list, bus, one)    # same phone twice

    system.cancel_ticket(booking.tickets[1].id)                # frees 1B
    offered = system.my_bookings("9000000101")[0]
    assert offered.tickets[0].seat == "1B" and offered.status == "PENDING_PAYMENT"
    system.pay(offered.id, "UPI", False)                       # Wait One doesn't pay...
    assert system.my_bookings("9000000102")[0].tickets[0].seat == "1B"   # ...so Wait Two gets it
    assert bus.waiting_list.is_empty()


def test_waiting_list_skips_a_priority_seat():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=1)                    # seats 1A (priority), 2A, 3A
    system.add_bus(bus)
    elder = Passenger("Lakshmi", 65, "Female", "9000000201", False)
    booking = system.book(bus, ["1A", "2A"], [elder, asha()])
    system.pay(booking.id, "UPI", True)
    system.pay(system.book(bus, ["3A"], [hari()]).id, "UPI", True)
    system.join_waiting_list(bus, Passenger("Wait One", 25, "Other", "9000000101", False))
    system.cancel_booking(booking.id)                          # frees 1A and 2A
    offered = system.my_bookings("9000000101")[0]
    assert offered.tickets[0].seat == "2A"                     # 1A isn't offered: 2A is free
    assert bus.is_free("1A")


# ---------- Priority seats and the seat map ----------

def test_priority_passengers():
    assert Passenger("Lakshmi", 65, "Female", "9000000201", False).priority    # 60 or older
    assert Passenger("Divya", 30, "Female", "9000000202", True).priority       # answered yes
    assert not asha().priority


def test_elderly_can_book_priority_seat():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=2)
    system.add_bus(bus)
    system.book(bus, ["1A"], [Passenger("Lakshmi", 65, "Female", "9000000201", False)])
    assert not bus.is_free("1A")


def test_yes_answer_can_book_priority_seat():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=2)
    system.add_bus(bus)
    system.book(bus, ["1A"], [Passenger("Divya", 30, "Female", "9000000202", True)])
    assert not bus.is_free("1A")


def test_non_priority_refused_while_other_seats_free():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=2)
    system.add_bus(bus)
    assert raises_error(system.book, bus, ["2A", "1A"], [asha(), hari()])   # Hari may not have 1A
    assert bus.free_seats == 6                                 # nothing was booked, not even 2A
    for row in range(3):
        for col in range(2):
            assert bus.seats[row][col] is None


def test_non_priority_can_book_when_bus_is_otherwise_full():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=2)
    system.add_bus(bus)
    system.book(bus, ["2A", "2B", "3A", "3B"], [asha(), asha(), asha(), asha()])
    system.book(bus, ["1A"], [hari()])                         # no other seat is free
    assert not bus.is_free("1A")


def test_small_bus_has_no_priority_row():
    system = BookingSystem()
    bus = make_bus("TN01", rows=1, seats=2)
    system.add_bus(bus)
    assert not bus.has_priority_row() and not bus.is_priority_seat("1A")
    system.book(bus, ["1A"], [hari()])                         # allowed: no priority row


def test_seat_stores_gender():
    system = BookingSystem()
    bus = make_bus("TN01")
    system.add_bus(bus)
    booking = system.book(bus, ["1A", "1B"], [asha(), hari()])
    assert bus.seats[0][0] == "F" and bus.seats[0][1] == "M"
    system.pay(booking.id, "UPI", True)
    system.cancel_booking(booking.id)
    assert bus.seats[0][0] is None and bus.seats[0][1] is None


def test_show_seats():
    system = BookingSystem()
    bus = make_bus("TN01", rows=3, seats=4)
    system.add_bus(bus)
    system.book(bus, ["1A"], [Passenger("Lakshmi", 65, "Female", "9000000201", False)])
    system.book(bus, ["2C"], [hari()])
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):                  # catch what show_seats prints
        bus.show_seats()
    lines = printed.getvalue().split("\n")
    assert lines[0] == "       A   B     C   D"
    assert lines[1] == " 1    [F] [P]   [P] [P]"                # aisle between B and C
    assert lines[2] == " 2    [ ] [ ]   [M] [ ]"
    assert "[P] priority (free)" in lines[4]                   # the legend


# ---------- Route planning ----------

def test_bfs_and_dijkstra():
    system = BookingSystem()
    system.add_bus(make_bus("TN01", "Chennai", "Madurai", fare=900))
    system.add_bus(make_bus("TN02", "Chennai", "Trichy", fare=300))
    system.add_bus(make_bus("TN03", "Trichy", "Madurai", fare=250))
    system.add_bus(make_bus("TN04", "Madurai", "Chennai", fare=650))
    system.add_bus(make_bus("TN05", "Salem", "Erode", fare=120))

    fewest = system.fewest_changes("Chennai", "Madurai")
    cheapest, total = system.cheapest_route("Chennai", "Madurai")
    assert [bus.number for bus in fewest] == ["TN01"]          # one bus
    assert [bus.number for bus in cheapest] == ["TN02", "TN03"] and total == 550
    assert system.fewest_changes("Chennai", "Erode") == []     # not connected
    assert system.cheapest_route("Erode", "Salem") == ([], 0)  # one-way only
    assert raises_error(system.fewest_changes, "Chennai", "chennai")


def test_earliest_bus_wins_a_tie():
    system = BookingSystem()
    system.add_bus(make_bus("TN01", "Chennai", "Madurai", time="21:00"))
    system.add_bus(make_bus("TN02", "Chennai", "Madurai", time="06:30"))   # added later, leaves earlier
    system.add_bus(make_bus("TN03", "Chennai", "Madurai", time="23:00"))
    assert [bus.number for bus in system.fewest_changes("Chennai", "Madurai")] == ["TN02"]
    assert [bus.number for bus in system.direct_buses(" chennai ", "MADURAI")] == ["TN02", "TN01", "TN03"]
    assert system.direct_buses("Madurai", "Chennai") == []


tests = [test_stack, test_queue, test_heap_gives_smallest_first, test_merge_sort,
         test_passenger_checks, test_bus_checks, test_seats, test_search_sorts_by_time_and_fare,
         test_cheapest_buses, test_booking_is_all_or_nothing, test_payment, test_refunds,
         test_gst, test_cancel_one_ticket, test_my_bookings, test_waiting_list,
         test_waiting_list_skips_a_priority_seat, test_priority_passengers,
         test_elderly_can_book_priority_seat, test_yes_answer_can_book_priority_seat,
         test_non_priority_refused_while_other_seats_free,
         test_non_priority_can_book_when_bus_is_otherwise_full, test_small_bus_has_no_priority_row,
         test_seat_stores_gender, test_show_seats, test_bfs_and_dijkstra, test_earliest_bus_wins_a_tie]

for test in tests:
    test()
    print("PASS", test.__name__)
print(f"All {len(tests)} tests passed.")
