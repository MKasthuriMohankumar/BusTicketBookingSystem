# Run with: py test_booking_system.py   Every line should say PASS; the older checkpoints print results to read.
import heapq
import random
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from io import StringIO

from booking_system import *
from main import (ADMIN_MENU, ADMIN_PIN, CUSTOMER_MENU, MAIN_MENU, ask_choice, ask_date, ask_int, ask_phone, ask_text,
                  ask_time, ask_yes_no, load_sample_data, run_menu)   # safe: main() doesn't start on import
from main import main as run_main

passenger_data = [
    ("Asha", 18, "Female", "9686525475"),     # valid
    ("Barath", -1, "Male", "9876543210"),     # bad age
    ("Chris", 21, "Male", "0000"),            # phone too short
    ("   ", 22, "Female", "4569875632"),      # blank name
    ("Deepa", "18", "Female", "9876543210"),  # age is a string
    ("Esha", True, "Female", "9876543210"),   # age is a bool
    ("Farhan", 25, "Male", "98abc65475"),     # letters in phone
    ("Gita", 30, "Female", "12ab"),           # short + letters
    ("Hari", 30, "male", "9123456780"),       # lowercase gender, valid
]

for name, age, gender, phone_number in passenger_data:
    try:
        p = Passenger(name, age, gender, phone_number)
        print("Created:", p)
    except (ValueError, TypeError) as e:
        print("Validation Error:", e)

# --- Seat map checkpoint ---
print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4)
bus.display_seats()                      # all [ ]

print()
big_bus = Bus("TN02", "Chennai", "Coimbatore", "20-12-2099", "22:30", 800, 12, 4)
big_bus.book_seat("10A")
big_bus.display_seats()                  # rows 9 and 10+ should line up

print()
try:
    Bus("TN03", "A", "B", "20-12-2099", "10:00", 100, 2, 30)   # 30 > 26 letters, should be rejected
except ValueError as e:
    print("Validation Error:", e)

# --- Label conversion checkpoint ---
print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 12, 4)
for label in ["1A", "3d", " 10B ", "12D"]:
    r, c = bus.label_to_index(label)
    print(f"{label!r:>7} -> ({r}, {c}) -> {bus.index_to_label(r, c)}")   # round trip

for bad in ["", "A", "3", "D3", "0A", "13A", "1E", "-1A", "1AB", 5]:
    try:
        bus.label_to_index(bad)
        print(f"{bad!r}: accepted (unexpected!)")
    except (ValueError, TypeError) as e:
        print(f"{bad!r}: {e}")

# --- Booking checkpoint (only book_seat / free_seat change seats from here on) ---
def try_action(action, label):
    try:
        print(f"{action.__name__}({label!r}) -> {action(label)}")
    except (ValueError, TypeError) as e:
        print(f"{action.__name__}({label!r}) -> Error: {e}")

print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4)
try_action(bus.book_seat, "1A")
try_action(bus.book_seat, "3c")
bus.display_seats()
print("is_available 1A:", bus.is_available("1A"), "| 1B:", bus.is_available("1B"))
print("Available:", bus.available_seats)          # 18

try_action(bus.book_seat, "1A")                   # already booked
print("Available:", bus.available_seats)          # still 18

try_action(bus.free_seat, "3C")
print("Available:", bus.available_seats)          # 19
try_action(bus.free_seat, "3C")                   # not booked
print("Available:", bus.available_seats)          # still 19

try_action(bus.book_seat, "9Z")                   # error from label_to_index

print()
small = Bus("TN04", "Salem", "Erode", "20-12-2099", "08:00", 120, 2, 2)
for label in ["1A", "1B", "2A", "2B"]:
    small.book_seat(label)
small.display_seats()
print("Available:", small.available_seats)        # 0
try_action(small.book_seat, "2B")                 # full bus -> already booked

# --- Ticket checkpoint ---
print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4)
asha = Passenger("Asha", 18, "Female", "9686525475")
hari = Passenger("Hari", 30, "Male", "9123456780")

t1 = Ticket(asha, bus, bus.book_seat("1a"))
print(t1)                                         # TKT1001, Seat 1A

for args in [("Asha", bus, "1B"), (asha, "TN01", "1B"), (asha, bus, "9Z")]:
    try:
        print("Created (unexpected!):", Ticket(*args))
    except (ValueError, TypeError) as e:
        print("Ticket Error:", e)

t2 = Ticket(hari, bus, bus.book_seat("1B"))
print(t2)                                         # TKT1002: failed tickets used no IDs
t3 = Ticket(asha, bus, bus.book_seat("2C"))
print(t3)                                         # TKT1003
print("Booked at:", t2.booking_time.strftime("%d-%m-%Y %H:%M"))

t1.cancel()
print(t1)                                         # CANCELLED
try:
    t1.cancel()
except ValueError as e:
    print("Ticket Error:", e)
print(t2)                                         # still CONFIRMED

# --- BusTicketBooking checkpoint ---
def try_call(method, *args):
    try:
        print(f"{method.__name__} -> {method(*args)}")
    except (ValueError, TypeError) as e:
        print(f"{method.__name__} -> Error: {e}")

print()
system = BusTicketBooking()
system.view_all_buses()                           # No buses available
tn01 = Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4)
system.add_bus(tn01)
system.add_bus(Bus("TN02", "Chennai", "Coimbatore", "20-12-2099", "22:30", 800, 12, 4))
try_call(system.add_bus, Bus("TN01", "Salem", "Erode", "20-12-2099", "08:00", 120, 2, 2))   # duplicate
try_call(system.add_bus, "TN03")                  # not a Bus
system.view_all_buses()                           # TN01 then TN02
try_call(system.get_bus, "TN99")                  # not found

print()
first = system.book_ticket("TN01", asha, "1a")
print(first)                                      # Seat 1A, CONFIRMED
try_call(system.book_ticket, "TN01", hari, "1A")  # already booked
try_call(system.book_ticket, "TN99", hari, "1B")  # no such bus
try_call(system.book_ticket, "TN01", "Hari", "1B")   # not a Passenger
print("1B still free:", tn01.is_available("1B"), "| Available:", tn01.available_seats)   # True, 19

print()
try_call(system.cancel_ticket, first.ticket_id)   # CANCELLED
print("1A free again:", tn01.is_available("1A"), "| Available:", tn01.available_seats)   # True, 20
try_call(system.book_ticket, "TN01", hari, "1A")  # Hari gets the freed seat
try_call(system.cancel_ticket, first.ticket_id)   # already cancelled
print("Hari keeps 1A:", not tn01.is_available("1A"), "| Available:", tn01.available_seats)   # True, 19
try_call(system.cancel_ticket, "TKT9999")         # not found

# --- Fare snapshot and bus number checkpoint ---
print()
old = system.book_ticket(" tn01", asha, "2A")     # finds TN01
tn01.fare = 900
new = system.book_ticket("TN01", asha, "2B")
print(old)                                        # still 650
print(new)                                        # 900
try_call(system.get_bus, " tn01")                 # found
try_call(system.add_bus, Bus(" tn01 ", "Salem", "Erode", "20-12-2099", "08:00", 120, 2, 2))   # duplicate
try_call(system.get_bus, 101)                     # not text

# --- Route search checkpoint ---
print()
system.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2099", "23:00", 700, 10, 4))
for route in [("Chennai", "Madurai"),                 # TN01 and TN03
              (" chennai ", "COIMBATORE"),            # TN02
              ("Madurai", "Chennai"),                 # [] (direction matters)
              ("Salem", "Erode")]:                    # []
    print(route, "->", [bus.bus_number for bus in system.search_by_route(*route)])
try_call(system.search_by_route, "Chennai", 101)      # not text

# --- Sort by fare checkpoint ---
print()
system.add_bus(Bus("TN05", "Salem", "Erode", "20-12-2099", "08:00", 120, 2, 2))
system.add_bus(Bus("TN06", "Chennai", "Trichy", "20-12-2099", "20:00", 700, 10, 4))   # same fare as TN03
print("Sorted: ", [(bus.bus_number, bus.fare) for bus in system.sort_by_fare()])   # TN05 TN03 TN06 TN02 TN01
print("Display:", [bus.bus_number for bus in system.buses])              # still TN01 TN02 TN03 TN05 TN06

small_system = BusTicketBooking()
print("No buses:", small_system.sort_by_fare())       # []
small_system.add_bus(tn01)
small_system.sort_by_fare().clear()                   # emptying the result must not empty the system
print("Buses left:", len(small_system.buses))         # 1

# --- Max fare search checkpoint ---
print()
for budget in [750, 120, 100, 5000]:                  # 3 buses, TN05 only, [], all 5
    found = system.search_by_max_fare(budget)
    expected = [bus for bus in system.sort_by_fare() if bus.fare <= budget]   # simple O(n) check
    print(budget, "->", [bus.bus_number for bus in found], "| matches:", found == expected)
print("No buses:", BusTicketBooking().search_by_max_fare(750))   # []
try_call(system.search_by_max_fare, "500")            # not a number

# --- Departure date checkpoint ---
print()
print(Bus("TN07", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4))   # 20 Dec 2099, 21:00
for date, time in [("31-02-2099", "21:00"), ("20-12-2099", "25:00"), ("2099-12-20", "21:00"), ("20-12-2099", "")]:
    try:
        print("Created (unexpected!):", Bus("TN08", "Chennai", "Madurai", date, time, 650, 5, 4))
    except ValueError as e:
        print("Validation Error:", e)

early = Bus("TN09", "Chennai", "Madurai", "20-12-2099", "9:00", 650, 5, 4)
late = Bus("TN10", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4)
next_year = Bus("TN11", "Chennai", "Madurai", "01-01-2100", "06:00", 650, 5, 4)
print("As strings:  ", "9:00" < "21:00")                # False: compares "9" with "2"
print("As datetimes:", early.departure < late.departure < next_year.departure)   # True

# --- Trip index checkpoint ---
print()
trips = BusTicketBooking()
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Coimbatore", "20-12-2099", "22:30", 800, 12, 4))
trips.add_bus(Bus("TN03", " CHENNAI ", "madurai", "20-12-2099", "23:00", 700, 10, 4))   # same key as TN01
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2099", "21:00", 650, 5, 4))      # next day, new key
try_call(trips.add_bus, Bus("TN01", "Salem", "Erode", "20-12-2099", "08:00", 120, 2, 2))   # duplicate
for (source, destination, date), buses in trips.trip_index.items():
    print(f"({source}, {destination}, {date}) -> {[bus.bus_number for bus in buses]}")   # [TN01, TN03] [TN02] [TN04]
print("Keys:", len(trips.trip_index))                 # 3: the rejected duplicate was not indexed

# --- Merge sort key checkpoint ---
print()
sample = [
    Bus("TN01", "Chennai", "Madurai", "21-12-2099", "06:00", 650, 5, 4),
    Bus("TN02", "Chennai", "Madurai", "20-12-2099", "21:00", 800, 5, 4),
    Bus("TN03", "Chennai", "Madurai", "20-12-2099", "9:00", 650, 5, 4),     # same fare as TN01
    Bus("TN04", "Chennai", "Madurai", "20-12-2099", "21:00", 500, 5, 4),    # same departure as TN02
]
for name, key in [("fare", lambda b: b.fare),              # TN04 TN01 TN03 TN02
                  ("departure", lambda b: b.departure)]:   # TN03 TN02 TN04 TN01
    result = merge_sort(sample, key=key)
    print(f"By {name}:", [b.bus_number for b in result], "| matches sorted():", result == sorted(sample, key=key))

# --- Trip search checkpoint ---
print()
trips = BusTicketBooking()
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2099", "23:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Madurai", "20-12-2099", "9:00", 800, 5, 4))
trips.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2099", "21:00", 500, 5, 4))
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2099", "06:00", 400, 5, 4))   # next day
for args in [("Chennai", "Madurai", "20-12-2099"),                   # by time: TN02 TN03 TN01
             (" chennai ", "MADURAI", " 20-12-2099 ", "fare"),       # by fare: TN03 TN01 TN02
             ("Chennai", "Madurai", "21-12-2099"),                   # TN04
             ("Madurai", "Chennai", "20-12-2099"),                   # [] (direction matters)
             ("Chennai", "Madurai", "25-12-2099")]:                  # [] (no trips that day)
    print(args, "->", [bus.bus_number for bus in trips.search_trips(*args)])

try_call(trips.search_trips, "Chennai", "Madurai", "31-02-2099")              # no such date
try_call(trips.search_trips, "Chennai", "Madurai", "20-12-2099", "seats")     # bad sort_by
try_call(trips.search_trips, "Madurai", "Chennai", "20-12-2099", "seats")     # still an error with no trips
try_call(trips.search_trips, "Chennai", 101, "20-12-2099")                    # not text

trips.search_trips("Chennai", "Madurai", "21-12-2099").clear()                # must not empty the index
print("TN04 still found:", len(trips.search_trips("Chennai", "Madurai", "21-12-2099")) == 1)   # True
print("Keys:", len(trips.trip_index))                                         # 2: searches added none

# --- search_trips tests ---
def check(description, actual, expected):
    print("PASS" if actual == expected else "FAIL", "|", description)
    if actual != expected:
        print(f"       expected {expected}, got {actual}")

def error_name(method, *args):
    # The name of the error raised, or None if there was no error.
    try:
        method(*args)
    except Exception as e:
        return type(e).__name__

print()
trips = BusTicketBooking()
# Added out of time order on purpose, so the tests can't pass just by keeping the order added.
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Madurai", "20-12-2099", "23:00", 500, 5, 4))
trips.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2099", "9:00", 650, 5, 4))    # same fare as TN01, but earlier
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2099", "06:00", 400, 5, 4))   # same route, next day

def found(*args):
    return [bus.bus_number for bus in trips.search_trips(*args)]

check("20th returns only its buses, 9:00 before 21:00", found("Chennai", "Madurai", "20-12-2099"), ["TN03", "TN01", "TN02"])
check("21st returns only its bus", found("Chennai", "Madurai", "21-12-2099"), ["TN04"])
check("fare: cheapest first, ties in time order", found("Chennai", "Madurai", "20-12-2099", "fare"), ["TN02", "TN03", "TN01"])
check("case and spaces are ignored", found(" CHENNAI ", "madurai", "20-12-2099"), ["TN03", "TN01", "TN02"])
check("missing route returns []", found("Salem", "Erode", "20-12-2099"), [])
check("missing date returns []", found("Chennai", "Madurai", "25-12-2099"), [])
check("bad date raises ValueError", error_name(trips.search_trips, "Chennai", "Madurai", "31-02-2099"), "ValueError")
check("bad sort_by raises ValueError", error_name(trips.search_trips, "Chennai", "Madurai", "20-12-2099", "seats"), "ValueError")

# --- Stack tests ---
print()
stack = Stack()
check("new stack is empty", (stack.is_empty(), len(stack)), (True, 0))
check("pop on empty raises IndexError", error_name(stack.pop), "IndexError")
check("peek on empty raises IndexError", error_name(stack.peek), "IndexError")
for item in ("A", "B", "C"):
    stack.push(item)
check("push adds items", (stack.is_empty(), len(stack)), (False, 3))
check("peek returns the top and keeps it", (stack.peek(), len(stack)), ("C", 3))
check("pop returns last in, first out", [stack.pop(), stack.pop(), stack.pop()], ["C", "B", "A"])
check("empty again after popping everything", (stack.is_empty(), len(stack)), (True, 0))
stack.push("D")
check("can be reused after emptying", stack.pop(), "D")
one, two = Stack(), Stack()
one.push("A")
check("stacks don't share items", len(two), 0)

# --- Seat selection tests ---
print()
bus = Bus("TN20", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)
bus.book_seat("2B")
selection = SeatSelection(bus)
check("undo with no picks raises ValueError", error_name(selection.undo), "ValueError")
check("pick returns the normalised label", [selection.pick(s) for s in ("1A", " 1b ", "3D")], ["1A", "1B", "3D"])
check("booked seat is rejected", error_name(selection.pick, "2B"), "ValueError")
check("same seat twice is rejected", error_name(selection.pick, "1a"), "ValueError")
check("seat that doesn't exist is rejected", error_name(selection.pick, "9A"), "ValueError")
check("rejected picks are not counted", len(selection), 3)
check("undo skips rejected picks and removes 3D", selection.undo(), "3D")
check("an undone seat can be picked again", selection.pick("3D"), "3D")
check("undo goes back newest first", [selection.undo() for _ in range(3)], ["3D", "1B", "1A"])
selection.pick("1A")
check("picking does not book the seat", (bus.is_available("1A"), bus.available_seats), (True, 11))
check("bus must be a Bus", error_name(SeatSelection, "TN20"), "TypeError")

# --- Booking tests ---
print()
system = BusTicketBooking()
system.add_bus(Bus("TN30", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4))
system.add_bus(Bus("TN31", "Chennai", "Salem", "20-12-2099", "22:00", 400, 3, 4))
asha = Passenger("Asha", 18, "Female", "9686525475")
hari = Passenger("Hari", 30, "Male", "9123456780")
t1 = system.book_ticket("TN30", asha, "1A")
t2 = system.book_ticket("TN30", hari, "1B")
other_bus = system.book_ticket("TN31", hari, "1A")
cancelled = system.book_ticket("TN30", hari, "1C")
system.cancel_ticket(cancelled.ticket_id)

check("no tickets is rejected", error_name(Booking, []), "ValueError")
check("a non-Ticket is rejected", error_name(Booking, [t1, "1B"]), "TypeError")
check("tickets on different buses are rejected", error_name(Booking, [t1, other_bus]), "ValueError")
check("the same ticket twice is rejected", error_name(Booking, [t1, t1]), "ValueError")
check("a cancelled ticket is rejected", error_name(Booking, [t1, cancelled]), "ValueError")
chosen = [t1, t2]
booking = Booking(chosen)
check("first ID is BKG5001: rejected bookings used none", booking.booking_id, "BKG5001")
check("next booking gets the next ID", Booking([other_bus]).booking_id, "BKG5002")
check("one ticket per seat and passenger", [(t.seat_label, t.passenger.name) for t in booking.tickets], [("1A", "Asha"), ("1B", "Hari")])
check("total fare adds every ticket", booking.total_fare, 1300)
system.get_bus("TN30").fare = 900
check("a later fare change doesn't affect the total", booking.total_fare, 1300)
chosen.clear()
check("clearing the caller's list doesn't affect it", len(booking), 2)
print(booking)

# --- All-or-nothing booking tests ---
print()
system = BusTicketBooking()
bus = Bus("TN40", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)
system.add_bus(bus)
ravi = Passenger("Ravi", 40, "Male", "9000000001")
selection = SeatSelection(bus)
for seat in ("1A", "1B", "1C"):
    selection.pick(seat)
check("too few passengers is rejected", error_name(system.book_selection, selection, [asha, hari]), "ValueError")
check("a non-Passenger is rejected", error_name(system.book_selection, selection, [asha, hari, "Ravi"]), "TypeError")
check("an empty selection is rejected", error_name(system.book_selection, SeatSelection(bus), []), "ValueError")

taken = system.book_ticket("TN40", ravi, "1C")        # someone else takes seat 3 after it was picked
ids_before = (Ticket.counter, Booking.counter)
check("seat 3 of 3 fails, so the booking fails", error_name(system.book_selection, selection, [asha, hari, ravi]), "ValueError")
check("seats 1 and 2 are released", (bus.is_available("1A"), bus.is_available("1B")), (True, True))
check("seat 3 still belongs to the other customer", (bus.is_available("1C"), taken.status), (False, "CONFIRMED"))
check("available count is restored", bus.available_seats, 11)
check("no tickets or bookings were saved", (len(system.tickets), len(system.bookings)), (1, 0))
check("no IDs were used up", (Ticket.counter, Booking.counter), ids_before)

selection.undo()                                      # drop 1C, pick another seat and try again
selection.pick("2A")
booking = system.book_selection(selection, [asha, hari, ravi])
check("retry books every seat in pick order", [(t.seat_label, t.passenger.name) for t in booking.tickets], [("1A", "Asha"), ("1B", "Hari"), ("2A", "Ravi")])
check("available count drops by 3", bus.available_seats, 8)
check("booking and tickets are saved", (system.bookings[booking.booking_id] is booking, len(system.tickets)), (True, 4))
check("booking the same selection twice fails", error_name(system.book_selection, selection, [asha, hari, ravi]), "ValueError")
check("the failed repeat did not free the booked seats", bus.available_seats, 8)

# --- Booking state tests ---
print()
system = BusTicketBooking()
bus = Bus("TN50", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)
system.add_bus(bus)

def hold(*labels):
    # Pick the seats and book them, which leaves a booking waiting for payment.
    selection = SeatSelection(bus)
    for label in labels:
        selection.pick(label)
    return system.book_selection(selection, [asha, hari][:len(labels)])

paid = hold("1A", "1B")
check("a new booking is waiting for payment", paid.status, "PENDING_PAYMENT")
check("its seats are held", (bus.is_available("1A"), bus.available_seats), (False, 10))
paid.confirm_payment()
check("payment ok confirms the booking", paid.status, "CONFIRMED")
check("paying twice is rejected", error_name(paid.confirm_payment), "ValueError")
check("a confirmed booking can't fail payment", error_name(paid.fail_payment), "ValueError")
check("the rejected moves changed nothing", (paid.status, bus.available_seats), ("CONFIRMED", 10))

failed = hold("2A", "2B")
failed.fail_payment()
check("payment failure is recorded", failed.status, "PAYMENT_FAILED")
check("its seats are released", (bus.is_available("2A"), bus.is_available("2B"), bus.available_seats), (True, True, 10))
check("its tickets are cancelled", [t.status for t in failed.tickets], ["CANCELLED", "CANCELLED"])
check("a failed booking can't be paid", error_name(failed.confirm_payment), "ValueError")
check("failing twice is rejected", error_name(failed.fail_payment), "ValueError")
check("an unknown status is rejected", error_name(hold("2A")._move_to, "PAID"), "ValueError")

partly = hold("3A", "3B")
partly.tickets[0].cancel()                            # directly, as cancel_ticket blocks this before payment
bus.free_seat("3A")
system.book_ticket("TN50", hari, "3A")                # another customer takes the freed seat
partly.fail_payment()
check("failure doesn't free a seat that was resold", (bus.is_available("3A"), bus.is_available("3B")), (False, True))
check("every status has an entry in the table", set(Booking.ALLOWED_MOVES), {"PENDING_PAYMENT", "CONFIRMED", "PAYMENT_FAILED", "CANCELLED"})

# --- Payment tests ---
print()
system = BusTicketBooking()
bus = Bus("TN60", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
system.add_bus(bus)
booking = hold("1A", "1B")
paid = hold("2A")
paid.confirm_payment()

check("booking must be a Booking", error_name(Payment, "BKG5001", "UPI"), "TypeError")
check("a paid booking is rejected", error_name(Payment, paid, "UPI"), "ValueError")
check("an unknown method is rejected", error_name(Payment, booking, "Cash"), "ValueError")
check("a method that isn't text is rejected", error_name(Payment, booking, 101), "TypeError")
check("the caller can't pass an amount", error_name(Payment, booking, "UPI", 1), "TypeError")
try:
    Payment(booking, "4111 1111 1111 1111")           # a well-known fake test number
except ValueError as e:
    check("the error message doesn't repeat the input", "4111" in str(e), False)

payment = Payment(booking, " upi ")
check("first ID is PAY7001: rejected payments used none", payment.payment_id, "PAY7001")
check("next payment gets the next ID", Payment(booking, "Card").payment_id, "PAY7002")
check("method is stored as its proper label", (payment.method, Payment(booking, "net banking").method), ("UPI", "Net Banking"))
check("payment knows its booking", payment.booking is booking, True)
check("amount comes from the booking", payment.amount, 1300)
check("a new payment is pending", payment.status, "PENDING")
check("creating a payment doesn't confirm the booking", booking.status, "PENDING_PAYMENT")
check("the timestamp is a datetime", isinstance(payment.payment_time, datetime), True)
print(payment)

# --- Pay tests ---
print()
system = BusTicketBooking()
bus = Bus("TN70", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
system.add_bus(bus)

booking = hold("1A", "1B")
check("book_selection holds the seats, unpaid", (booking.status, bus.available_seats), ("PENDING_PAYMENT", 10))
check("unknown booking is rejected", error_name(system.pay, "BKG9999", "UPI", True), "ValueError")
check("bad method is rejected", error_name(system.pay, booking.booking_id, "Cash", True), "ValueError")
check("confirm must be a bool, not 'no'", error_name(system.pay, booking.booking_id, "UPI", "no"), "TypeError")
check("rejected calls change nothing", (booking.status, bus.available_seats, len(system.payments)), ("PENDING_PAYMENT", 10, 0))

payment = system.pay(booking.booking_id, "UPI", True)
check("confirm=True: payment and booking both succeed", (payment.status, booking.status), ("SUCCESS", "CONFIRMED"))
check("the seats stay booked", bus.available_seats, 10)
check("the payment is stored by ID", system.payments[payment.payment_id] is payment, True)
check("paying again is rejected", error_name(system.pay, booking.booking_id, "Card", True), "ValueError")
check("a paid booking can't be failed", error_name(system.pay, booking.booking_id, "Card", False), "ValueError")
check("the paid seats are still booked", (bus.available_seats, len(system.payments)), (10, 1))

booking = hold("2A", "2B")
payment = system.pay(booking.booking_id, "Card", False)
check("confirm=False: payment and booking both fail", (payment.status, booking.status), ("FAILED", "PAYMENT_FAILED"))
check("every seat is released", (bus.is_available("2A"), bus.is_available("2B"), bus.available_seats), (True, True, 10))
check("every ticket is cancelled", [t.status for t in booking.tickets], ["CANCELLED", "CANCELLED"])
check("the failed payment is stored too", system.payments[payment.payment_id] is payment, True)

resold = hold("2A")                                   # another customer takes a released seat
check("failing the old booking again is rejected", error_name(system.pay, booking.booking_id, "Card", False), "ValueError")
check("the new customer keeps the seat", (bus.is_available("2A"), resold.status), (False, "PENDING_PAYMENT"))

# --- make_passengers tests ---
def error_message(method, *args):
    # The text of the error raised, or None if there was no error.
    try:
        method(*args)
    except Exception as e:
        return str(e)

print()
good = ("Asha", 18, "Female", "9686525475")
made = make_passengers([good, ("Hari", 30, "male", "9123456780")])
check("valid details make Passengers in order", [(type(p).__name__, p.name) for p in made], [("Passenger", "Asha"), ("Passenger", "Hari")])
check("no details gives an empty list", make_passengers([]), [])
check("the error says which passenger", error_message(make_passengers, [good, ("Barath", -1, "Male", "9876543210")]), "Passenger 2: Age must be between 1 and 120")
check("counting starts at 1", error_message(make_passengers, [("  ", 22, "Female", "4569875632"), good]), "Passenger 1: Name must be entered")
check("only the first problem is reported", error_message(make_passengers, [good, ("  ", 22, "Female", "4569875632"), ("Chris", 21, "Male", "0000")]), "Passenger 2: Name must be entered")
wrong_type = [good, good, ("Deepa", "18", "Female", "9876543210")]
check("a TypeError keeps its message", error_message(make_passengers, wrong_type), "Passenger 3: Age must be a whole number")
check("but is raised as a ValueError", error_name(make_passengers, wrong_type), "ValueError")
check("a missing field is a ValueError", error_name(make_passengers, [("Asha", 18, "Female")]), "ValueError")
check("a name of None is a ValueError", error_name(make_passengers, [(None, 18, "Female", "9686525475")]), "ValueError")

selection = SeatSelection(bus)
selection.pick("3A")
selection.pick("3B")
booking = system.book_selection(selection, made)
system.pay(booking.booking_id, "Net Banking", True)
check("picks -> passengers -> payment works end to end", (booking.status, [(t.seat_label, t.passenger.name) for t in booking.tickets]), ("CONFIRMED", [("3A", "Asha"), ("3B", "Hari")]))

# --- E-ticket tests ---
print()
system = BusTicketBooking()
bus = Bus("TN80", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 12, 4)   # hold() uses this system and bus
system.add_bus(bus)
selection = SeatSelection(bus)
for label in ("1A", "1B", "10C"):
    selection.pick(label)
people = make_passengers([
    ("Asha", 8, "Female", "9686525475"),
    ("Venkatasubramanian Raghunathan", 45, "Male", "9123456780"),
    ("Ravi", 101, "Other", "9000000001"),
])
booking = system.book_selection(selection, people)
check("a pending booking has no e-ticket", error_name(format_e_ticket, booking), "ValueError")
payment = system.pay(booking.booking_id, "UPI", True)
check("payment amount is the total fare", (payment.amount, booking.total_fare), (1950, 1950))

text = format_e_ticket(booking)
wanted = [booking.booking_id, payment.payment_id, "UPI", "TN80", "Chennai → Madurai", "20 Dec 2099, 21:00",
          "9686525475", "₹650", "₹1950", booking.tickets[0].booking_time.strftime("%d %b %Y, %H:%M")]
for ticket in booking.tickets:
    wanted += [ticket.ticket_id, f" {ticket.seat_label} ", ticket.passenger.name, f" {ticket.passenger.age} ", ticket.passenger.gender]
check("the e-ticket has every detail", [value for value in wanted if value not in text], [])

lines = text.split("\n")
header = next(line for line in lines if line.startswith("Ticket"))
rows = [line for line in lines if line.startswith("TKT")]
check("one row per ticket", len(rows), 3)
check("left-aligned columns start under their headings", [[row.index(value) for value in (t.seat_label + " ", t.passenger.name, t.passenger.gender, t.status)] for row, t in zip(rows, booking.tickets)],
      [[header.index(name) for name in ("Seat", "Name", "Gender", "Status")]] * 3)
check("fares end under their heading", [row.index("₹650") + 4 for row in rows], [header.index("Fare") + 4] * 3)

failed = hold("2A")
system.pay(failed.booking_id, "Card", False)
check("a failed booking has no e-ticket", error_name(format_e_ticket, failed), "ValueError")
unpaid = hold("2B")
unpaid.confirm_payment()                              # skips pay(), so there is no payment to show
check("confirmed without a payment has no e-ticket", error_name(format_e_ticket, unpaid), "ValueError")
check("booking must be a Booking", error_name(format_e_ticket, "BKG5001"), "TypeError")
print()
print(text)
system.cancel_ticket(booking.tickets[2].ticket_id)
check("a ticket cancelled later is marked", "CANCELLED" in format_e_ticket(booking), True)

# --- Departed bus and unpaid cancellation tests ---
print()
system = BusTicketBooking()
bus = Bus("TN90", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
gone = Bus("TN91", "Chennai", "Madurai", "01-01-2020", "21:00", 650, 3, 4)
system.add_bus(bus)
system.add_bus(gone)
check("has_departed compares with now", (gone.has_departed(), bus.has_departed()), (True, False))
check("book_ticket rejects a departed bus", error_message(system.book_ticket, "TN91", asha, "1A"), "Bus TN91 has already departed")
selection = SeatSelection(gone)
selection.pick("1A")
check("book_selection rejects a departed bus", error_message(system.book_selection, selection, [asha]), "Bus TN91 has already departed")
check("no seat was taken on it", gone.available_seats, 12)

booking = hold("1A", "1B")
first = booking.tickets[0]
check("a ticket can't be cancelled before payment", error_name(system.cancel_ticket, first.ticket_id), "ValueError")
check("the rejected cancel changed nothing", (first.status, bus.available_seats), ("CONFIRMED", 10))
system.pay(booking.booking_id, "UPI", True)
system.cancel_ticket(first.ticket_id)
check("after payment it can be cancelled", (first.status, bus.available_seats), ("CANCELLED", 11))
single = system.book_ticket("TN90", hari, "2A")
system.cancel_ticket(single.ticket_id)
check("a ticket without a booking can still be cancelled", (single.status, bus.available_seats), ("CANCELLED", 11))
unpaid = hold("3A", "3B")
system.pay(unpaid.booking_id, "UPI", False)
check("a failed payment still releases every seat", (unpaid.status, bus.available_seats), ("PAYMENT_FAILED", 11))

# --- Queue tests ---
print()

def make_queue(*values):
    queue = Queue()
    for value in values:
        queue.enqueue(value)
    return queue

def state(queue):
    # The values, the size, and the values at head and tail (None if there is no node).
    head, tail = queue._head, queue._tail
    return list(queue), len(queue), head and head.value, tail and tail.value

EMPTY = ([], 0, None, None)
queue = Queue()
check("new queue is empty", (queue.is_empty(), state(queue)), (True, EMPTY))
check("dequeue on empty raises IndexError", error_name(queue.dequeue), "IndexError")
check("peek on empty raises IndexError", error_name(queue.peek), "IndexError")
check("remove on empty raises ValueError", error_name(queue.remove, "A"), "ValueError")
queue.enqueue("A")
check("first enqueue sets head and tail to the same node", (queue._head is queue._tail, state(queue)), (True, (["A"], 1, "A", "A")))
check("dequeue the last item clears head and tail", (queue.dequeue(), state(queue)), ("A", EMPTY))
queue.enqueue("B")
check("can be reused after emptying", state(queue), (["B"], 1, "B", "B"))

queue = make_queue("A", "B", "C")
check("peek returns the front and keeps it", (queue.peek(), len(queue)), ("A", 3))
check("iterating twice gives the same values", (list(queue), list(queue)), (["A", "B", "C"], ["A", "B", "C"]))
check("dequeue is first in, first out", [queue.dequeue() for _ in range(3)], ["A", "B", "C"])

for value, expected in [("A", (["B", "C", "D"], 3, "B", "D")),      # head
                        ("B", (["A", "C", "D"], 3, "A", "D")),      # middle
                        ("C", (["A", "B", "D"], 3, "A", "D"))]:     # tail
    queue = make_queue("A", "B", "C")
    queue.remove(value)
    queue.enqueue("D")                                # would be lost if tail were wrong
    check(f"remove {value} from A B C, then enqueue D", state(queue), expected)
queue = make_queue("A")
queue.remove("A")
check("remove the only item clears head and tail", state(queue), EMPTY)
queue = make_queue("A", "B", "A")
queue.remove("A")
check("remove takes only the first match", state(queue), (["B", "A"], 2, "B", "A"))
check("remove a missing value raises ValueError", error_name(queue.remove, "Z"), "ValueError")
check("the failed remove changed nothing", state(queue), (["B", "A"], 2, "B", "A"))

# --- My bookings tests ---
print()
system = BusTicketBooking()
bus = Bus("TN95", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
system.add_bus(bus)
older = hold("1A", "1B")                              # Asha is the first passenger, Hari the second
newer = hold("1C")
selection = SeatSelection(bus)
selection.pick("2A")
haris = system.book_selection(selection, [hari])

check("newest booking comes first", system.my_bookings(asha.phone_number) == [newer, older], True)
check("spaces around the phone are ignored", system.my_bookings(f" {asha.phone_number} ") == [newer, older], True)
check("only the first passenger's phone is used", system.my_bookings(hari.phone_number) == [haris], True)
check("unknown phone returns []", system.my_bookings("9999999999"), [])
check("a phone that isn't text is rejected", error_name(system.my_bookings, 9686525475), "TypeError")
system.my_bookings(asha.phone_number).clear()
check("clearing the result doesn't affect the index", len(system.my_bookings(asha.phone_number)), 2)

selection = SeatSelection(bus)
selection.pick("3A")
selection.pick("3B")
system.book_ticket("TN95", hari, "3B")                # someone else takes the second seat
check("a booking that fails is not indexed", (error_name(system.book_selection, selection, [ravi, hari]), system.my_bookings(ravi.phone_number)), ("ValueError", []))
check("searches and failures added no keys", len(system.bookings_by_phone), 2)
system.pay(newer.booking_id, "UPI", False)
check("a booking whose payment failed is still listed", [b.status for b in system.my_bookings(asha.phone_number)], ["PAYMENT_FAILED", "PENDING_PAYMENT"])

# --- Cancellation and refund tests ---
print()
second = timedelta(seconds=1)
for time_left, expected in [(timedelta(days=3), 100), (timedelta(hours=24), 100), (timedelta(hours=24) - second, 50),
                            (timedelta(hours=6), 50), (timedelta(hours=6) - second, 0), (second, 0)]:
    check(f"{time_left} before departure refunds {expected}%", BusTicketBooking.refund_percent(time_left), expected)
check("no refund rule after departure", error_name(BusTicketBooking.refund_percent, -second), "ValueError")

system = BusTicketBooking()
bus = Bus("TN96", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
system.add_bus(bus)

def leaves_in(hours):
    bus.departure = datetime.now() + timedelta(hours=hours)

def buy(*labels):
    booking = hold(*labels)
    system.pay(booking.booking_id, "UPI", True)
    return booking

leaves_in(48)
booking = buy("1A", "1B")
check("over 24 hours: full refund", system.cancel_booking(booking.booking_id), 1300)
check("booking is cancelled and stores the refund", (booking.status, booking.refund_amount), ("CANCELLED", 1300))
check("its tickets are cancelled and seats freed", ([t.status for t in booking.tickets], bus.available_seats), (["CANCELLED", "CANCELLED"], 12))
other = buy("1A")                                     # another customer takes a freed seat
check("cancelling twice is rejected", error_name(system.cancel_booking, booking.booking_id), "ValueError")
check("the new customer keeps the seat", (bus.is_available("1A"), booking.refund_amount), (False, 1300))
check("a cancelled booking has no e-ticket", error_name(format_e_ticket, booking), "ValueError")
check("unknown booking is rejected", error_name(system.cancel_booking, "BKG9999"), "ValueError")

pending = hold("2A")
check("an unpaid booking can't be cancelled", (error_name(system.cancel_booking, pending.booking_id), pending.status), ("ValueError", "PENDING_PAYMENT"))
system.pay(pending.booking_id, "UPI", False)
check("nor can one whose payment failed", error_name(system.cancel_booking, pending.booking_id), "ValueError")

leaves_in(10)
check("6 to 24 hours: half refund", system.cancel_booking(buy("2A", "2B").booking_id), 650)
leaves_in(3)
booking = buy("2A")
check("under 6 hours: cancelled, but no refund", (system.cancel_booking(booking.booking_id), booking.status), (0, "CANCELLED"))

leaves_in(48)
booking = buy("3A", "3B")
one, two = booking.tickets
check("one ticket is refunded alone", system.cancel_ticket(one.ticket_id).refund, 650)
check("the booking stays confirmed", (booking.status, two.status, booking.refund_amount), ("CONFIRMED", "CONFIRMED", 650))
check("the same ticket can't be refunded twice", (error_name(system.cancel_ticket, one.ticket_id), booking.refund_amount), ("ValueError", 650))
leaves_in(10)
check("cancel_booking refunds only what was left, at today's rate", system.cancel_booking(booking.booking_id), 325)
check("the booking stores both refunds", booking.refund_amount, 975)

leaves_in(48)
booking = buy("3A", "3B")
for ticket in booking.tickets:
    system.cancel_ticket(ticket.ticket_id)
check("cancelling the last ticket cancels the booking", (booking.status, booking.refund_amount), ("CANCELLED", 1300))
single = system.book_ticket("TN96", hari, "3A")
check("a ticket that was never paid for has no refund", system.cancel_ticket(single.ticket_id).refund, 0)

booking = buy("3A")
leaves_in(-1)
check("a departed booking can't be cancelled", error_message(system.cancel_booking, booking.booking_id), "Bus TN96 has already departed")
check("nor can one of its tickets", error_message(system.cancel_ticket, booking.tickets[0].ticket_id), "Bus TN96 has already departed")
check("the rejected cancels changed nothing", (booking.status, booking.refund_amount, bus.is_available("3A")), ("CONFIRMED", 0, False))

# --- Waiting list tests ---
print()
system = BusTicketBooking()
bus = Bus("TN97", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 1, 3)   # hold() uses this system and bus
system.add_bus(bus)
w1, w2, w3, w4 = make_passengers([(f"Waiter{n}", 30, "Other", f"900000010{n}") for n in (1, 2, 3, 4)])

def waiting():
    return [passenger.name for passenger in bus.waiting_list]

def latest(passenger):
    # The seat and status of the passenger's newest booking, or None if they have none.
    bookings = system.my_bookings(passenger.phone_number)
    return (bookings[0].tickets[0].seat_label, bookings[0].status) if bookings else None

pair = buy("1A", "1B")
check("joining a bus that isn't full is rejected", error_message(system.join_waiting_list, "TN97", w1), "Bus TN97 still has 1 seat(s) available")
single = buy("1C")
check("joining a full bus returns your position", [system.join_waiting_list("tn97", w) for w in (w1, w2, w3, w4)], [1, 2, 3, 4])
same_phone = Passenger("Someone Else", 50, "Female", w2.phone_number)
check("a duplicate phone is rejected", error_name(system.join_waiting_list, "TN97", same_phone), "ValueError")
check("a non-Passenger is rejected", error_name(system.join_waiting_list, "TN97", "Waiter1"), "TypeError")
check("the rejected joins changed nothing", waiting(), ["Waiter1", "Waiter2", "Waiter3", "Waiter4"])

check("leaving from the middle", (system.leave_waiting_list("TN97", f" {w3.phone_number} ").name, waiting()), ("Waiter3", ["Waiter1", "Waiter2", "Waiter4"]))
check("leaving when not on the list is rejected", error_name(system.leave_waiting_list, "TN97", w3.phone_number), "ValueError")
check("they can join again, at the back", (system.join_waiting_list("TN97", w3), waiting()), (4, ["Waiter1", "Waiter2", "Waiter4", "Waiter3"]))

system.cancel_ticket(single.tickets[0].ticket_id)
check("cancel_ticket gives the seat to the first person, unpaid", latest(w1), ("1C", "PENDING_PAYMENT"))
check("the second person is still waiting", (waiting(), latest(w2)), (["Waiter2", "Waiter4", "Waiter3"], None))
check("the bus is still full", bus.available_seats, 0)

w1_booking = system.my_bookings(w1.phone_number)[0]
system.pay(w1_booking.booking_id, "UPI", False)
check("a failed payment passes the seat to the next person", (w1_booking.status, latest(w2), waiting()), ("PAYMENT_FAILED", ("1C", "PENDING_PAYMENT"), ["Waiter4", "Waiter3"]))
system.pay(system.my_bookings(w2.phone_number)[0].booking_id, "UPI", True)
check("paying confirms their booking and moves nobody", (latest(w2), waiting()), (("1C", "CONFIRMED"), ["Waiter4", "Waiter3"]))

check("cancelling still returns the refund", system.cancel_booking(pair.booking_id), 1300)
check("two freed seats go to two people, in order", (latest(w4), latest(w3), waiting()), (("1A", "PENDING_PAYMENT"), ("1B", "PENDING_PAYMENT"), []))
system.pay(system.my_bookings(w3.phone_number)[0].booking_id, "UPI", False)
check("with nobody waiting, the seat becomes available", (bus.is_available("1B"), bus.available_seats), (True, 1))

hold("1B")
system.join_waiting_list("TN97", w1)
leaves_in(-1)
system.pay(system.my_bookings(w4.phone_number)[0].booking_id, "UPI", False)
check("no seat is offered on a departed bus", (waiting(), bus.available_seats), (["Waiter1"], 1))
check("joining a departed bus is rejected", error_message(system.join_waiting_list, "TN97", w2), "Bus TN97 has already departed")

# --- Input helper tests ---
def run_scripted(function, *args, answers):
    # Calls function with a fake input that returns the answers in order.
    # Returns its result, what it printed, and any answers it never asked for.
    script = iter(answers)
    printed = StringIO()
    with redirect_stdout(printed):
        result = function(*args, input_func=lambda prompt: next(script))
    return result, printed.getvalue(), list(script)

print()
check("ask_text skips empty answers and strips", run_scripted(ask_text, "?", answers=["", "   ", " Asha "]),
      ("Asha", "Please enter something.\n" * 2, []))
result, printed, unused = run_scripted(ask_int, "?", 1, 5, answers=["abc", "2.5", "", "0", "6", "-1", " 5 "])
check("ask_int rejects text, decimals and out of range", (result, unused), (5, []))
check("ask_int says why each time", printed.splitlines(), ["Please enter a whole number."] * 3 + ["Please enter a number from 1 to 5."] * 3)
check("ask_int accepts the lowest value", run_scripted(ask_int, "?", 1, 5, answers=["1"]), (1, "", []))
check("ask_choice ignores case, returns the proper spelling", run_scripted(ask_choice, "?", Payment.VALID_METHODS, answers=["cash", "", " upi "]),
      ("UPI", "Please enter one of: UPI, Card, Net Banking.\n" * 2, []))
check("ask_yes_no returns True for y", run_scripted(ask_yes_no, "?", answers=["maybe", "yes", "Y"])[0] is True, True)
check("ask_yes_no returns False for n", run_scripted(ask_yes_no, "?", answers=["", "n"])[0] is False, True)
check("ask_date rejects impossible dates", run_scripted(ask_date, "?", answers=["31-02-2099", "2099-12-20", "", " 20-12-2099 "])[0::2], ("20-12-2099", []))

# --- Menu tests ---
print()
system = BusTicketBooking()
bus = Bus("TN98", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 3, 4)   # hold() uses this system and bus
system.add_bus(bus)
booking = hold("1A")

calls = []
def works(system, input_func):
    calls.append("works")
def breaks_a_rule(system, input_func):
    raise ValueError("Seat 1A is already booked")

_, printed, unused = run_scripted(run_menu, "Test", {"1": ("Works", works), "2": ("Breaks", breaks_a_rule)}, system,
                                  answers=["9", "", "2", "1", "0"])
check("the menu is printed from the table", printed.startswith("\n=== Test ===\n1. Works\n2. Breaks\n0. Back\n"), True)
check("a bad option is asked again", printed.count("Please enter one of: 1, 2, 0."), 2)
check("a ValueError is shown and the menu carries on", ("Sorry: Seat 1A is already booked" in printed, calls), (True, ["works"]))
check("0 leaves the menu", unused, [])

check("every menu entry is a label and a function", all(isinstance(label, str) and callable(action)
      for menu in (MAIN_MENU, CUSTOMER_MENU, ADMIN_MENU) for label, action in menu.values()), True)

check("ask_time rejects bad times", run_scripted(ask_time, "?", answers=["25:00", "9pm", "", "21:30"])[0::2], ("21:30", []))
check("ask_phone rejects bad numbers", run_scripted(ask_phone, "?", answers=["123", "98abc65475", "²²²²²²²²²²", " 9686525475 "])[0::2], ("9686525475", []))
check("a bad date has a friendly message", error_message(Bus.parse_date, "31-02-2099"), "Date must be a real date as DD-MM-YYYY, e.g. 25-12-2026")
check("sort_by ignores case and spaces", len(system.search_trips("Chennai", "Madurai", "20-12-2099", " FARE ")), 1)
check("IDs ignore case and spaces", system.get_booking(f" {booking.booking_id.lower()} ") is booking, True)

# --- Whole flow tests: a scripted customer ---
print()

def customer(*answers):
    # Runs the customer menu and returns what it printed. Fails loudly if the script is too long or too short.
    _, printed, unused = run_scripted(run_menu, "Customer", CUSTOMER_MENU, system, answers=[*answers, "0"])
    assert not unused, f"never asked for: {unused}"
    return printed

SEARCH = ["1", "chennai", "MADURAI", "20-12-2099", "time"]
ASHA = ["Asha", "18", "female", "9686525475"]
HARI = ["Hari", "30", "Male", "9123456780"]
system = BusTicketBooking()
bus = Bus("TN99", "Chennai", "Madurai", "20-12-2099", "21:00", 650, 1, 3)   # hold() and leaves_in() use this bus
system.add_bus(bus)

printed = customer(*SEARCH, "5", "1",                        # no bus number 5
                   "u", "1a", "1A", "9Z", "1b", "1c", "u", "d",   # bad picks, then undo 1C
                   *ASHA, "Hari", "abc", "200", "30", "Male", "123", "9123456780",
                   "y", "cash", "upi", "y")
[booking] = system.my_bookings("9686525475")
check("search, pick, undo, details, pay: booking is confirmed", (booking.status, [(t.seat_label, t.passenger.name) for t in booking.tickets]), ("CONFIRMED", [("1A", "Asha"), ("1B", "Hari")]))
check("the e-ticket is shown", format_e_ticket(booking) in printed, True)
check("a bad seat doesn't lose the seats already picked", "Sorry: Seat 1A is already picked\nPicked: 1A\n" in printed, True)
check("undo gave 1C back", bus.available_seats, 1)

printed = customer(*SEARCH, "1", "1C", "d", *HARI, "y", "Card", "n")
check("payment fails: seats are released", ("Payment failed, seats released." in printed, bus.is_available("1C")), (True, True))
printed = customer(*SEARCH, "1", "1C", "d", *HARI, "n")
check("saying no to the summary books nothing", ("Nothing was booked." in printed, bus.available_seats, len(system.bookings)), (True, 1, 2))
check("done with no picks books nothing", ("nothing was booked" in customer(*SEARCH, "1", "d"), len(system.bookings)), (True, 2))
check("0 leaves the bus list", "=== Customer ===" in customer(*SEARCH, "0"), True)
check("no buses found is explained", "No buses found" in customer("1", "Salem", "Erode", "20-12-2099", "fare"), True)

hold("1C")                                            # the bus is now full
RAVI = ["Ravi", "40", "Male", "9000000001"]
check("a full bus offers the waiting list", "You are number 1 on the waiting list." in customer(*SEARCH, "1", "y", *RAVI), True)
check("the same phone can't join twice", "Sorry: This phone number is already" in customer(*SEARCH, "1", "y", *RAVI), True)
printed = customer("5", booking.tickets[1].ticket_id.lower(), "y")
check("cancelling a ticket shows the refund", "Ticket cancelled. Refund: ₹650" in printed, True)
check("the waiting customer is told to pay", "waiting for payment" in customer("2", "9000000001"), True)
[offered] = system.my_bookings("9000000001")
customer("3", offered.booking_id, "UPI", "y")
check("and can pay for the seat", offered.status, "CONFIRMED")
check("a paid booking can't be paid again", "Sorry: Booking" in customer("3", offered.booking_id), True)
check("cancelling a booking shows the refund", "Booking cancelled. Refund: ₹650" in customer("4", booking.booking_id, "y"), True)
check("saying no keeps the booking", (customer("4", offered.booking_id, "n") and offered.status), "CONFIRMED")
check("an unknown ID returns to the menu", customer("4", "XYZ", "5", "XYZ").count("not found"), 2)
hold("1A")
customer(*SEARCH, "1", "y", *HARI)
check("leaving the waiting list", ("Hari has left" in customer("6", "tn99", "9123456780"), len(bus.waiting_list)), (True, 0))
leaves_in(-1)                                         # the index still files it under 20-12-2099
check("a departed bus is not offered", "No buses found" in customer(*SEARCH), True)

# --- Admin and start-up tests ---
print()
system = BusTicketBooking()
load_sample_data(system)
check("sample data: 9 buses, none departed", (len(system.buses), any(b.has_departed() for b in system.buses)), (9, False))
check("one sample bus is tiny, one is in the 50% refund band", (min(b.total_seats for b in system.buses), system.current_refund_percent(system.get_bus("TN30"))), (2, 50))
_, printed, unused = run_scripted(run_menu, "Main", MAIN_MENU, system, answers=[
    "2", "0000",                                                         # wrong PIN: back to the main menu
    "2", ADMIN_PIN,
    "1", "KA01", "Mysuru", "Hosur", "20-12-2099", "10:00", "300", "2", "27", "2",   # 27 seats per row is too many
    "1", "ka01", "Mysuru", "Hosur", "20-12-2099", "10:00", "300", "2", "2",   # duplicate
    "1", "KA02", "Mysuru", "Hosur", "01-01-2020", "10:00", "300", "2", "2",   # in the past
    "2", "3", "ka01", "3", "nope", "0", "0"])
check("a wrong PIN is refused", "Sorry: Wrong PIN" in printed, True)
check("admin can add a bus, but not a duplicate or a past one", (len(system.buses), "Sorry: Bus KA01 already exists" in printed, "Sorry: The departure time is in the past" in printed), (10, True, True))
check("admin can view a bus and its waiting list", ("Waiting list: 0" in printed, "Sorry: Bus NOPE not found" in printed, unused), (True, True, []))

def stop_with(error, *answers):
    # Runs the whole program, raising error once the answers run out. Returns the last line printed.
    script = iter(answers)
    def fake_input(prompt):
        for answer in script:
            return answer
        raise error
    printed = StringIO()
    with redirect_stdout(printed):
        run_main(fake_input)
    return printed.getvalue().splitlines()[-1]

for error in (KeyboardInterrupt, EOFError):
    check(f"{error.__name__} at the menu exits cleanly", stop_with(error), "Goodbye!")
    check(f"{error.__name__} in the middle of a booking exits cleanly", stop_with(error, "1", "1", "Chennai"), "Goodbye!")
check("Exit says goodbye", stop_with(AssertionError, "0"), "Goodbye!")

# --- MinHeap tests ---
print()

def make_heap(*values, key=lambda value: value):
    heap = MinHeap(key)
    for value in values:
        heap.push(value)
    return heap

def pop_all(heap):
    return [heap.pop() for _ in range(len(heap))]

def is_valid_heap(heap):
    # The heap property: no item is smaller than its parent.
    keys = [heap._key(item) for item in heap._items]
    return all(keys[(i - 1) // 2] <= keys[i] for i in range(1, len(keys)))

heap = make_heap()
check("new heap is empty", (heap.is_empty(), len(heap)), (True, 0))
check("pop on empty raises IndexError", error_name(heap.pop), "IndexError")
check("peek on empty raises IndexError", error_name(heap.peek), "IndexError")
heap.push(5)
check("pop the only item", (heap.pop(), heap.is_empty()), (5, True))
heap.push(7)
check("can be reused after emptying", (heap.peek(), len(heap)), (7, 1))
check("a smaller item sifts up to the top", make_heap(400, 750, 650, 800, 120)._items, [120, 400, 650, 800, 750])
check("peek returns the smallest and keeps it", (lambda h: (h.peek(), len(h)))(make_heap(3, 1, 2)), (1, 3))
check("two items: a parent with one child", pop_all(make_heap(2, 1)), [1, 2])
heap = make_heap(120, 400, 650, 800, 750)
heap.pop()
check("pop moves the smaller child up", heap._items, [400, 750, 650, 800])
check("equal keys all come out", pop_all(make_heap(2, 1, 2, 1, 2)), [1, 1, 2, 2, 2])
check("key decides the order", pop_all(make_heap("ccc", "a", "bb", key=len)), ["a", "bb", "ccc"])

numbers = [(i * 37) % 101 for i in range(200)]        # a fixed shuffle, with repeats
heap = make_heap()
valid = True
for number in numbers:
    heap.push(number)
    valid = valid and is_valid_heap(heap)
popped = []
while not heap.is_empty():
    popped.append(heap.pop())
    valid = valid and is_valid_heap(heap)
check("the heap property holds after every push and pop", valid, True)
check("popping everything gives sorted order", popped, sorted(numbers))

# heapq is Python's own heap: used only here, as a second opinion on ours.
check("test plan example comes out sorted", pop_all(make_heap(650, 120, 800, 400, 750)), [120, 400, 650, 750, 800])
rng = random.Random(11)            # fixed seed, so a failure can be repeated
matches = True
for _ in range(200):
    ours, theirs = make_heap(), []
    for _ in range(60):
        if theirs and rng.random() < 0.4:
            matches = matches and ours.pop() == heapq.heappop(theirs)
        else:
            number = rng.randint(0, 20)      # a small range, so equal keys are common
            ours.push(number)
            heapq.heappush(theirs, number)
        matches = matches and len(ours) == len(theirs) and is_valid_heap(ours)
check("random pushes and pops match heapq", matches, True)

# --- Cheapest buses tests ---
print()
system = BusTicketBooking()
check("no buses gives []", system.cheapest_buses(3), [])
for number, time, fare in [("TN01", "21:00", 650), ("TN02", "06:30", 800), ("TN03", "23:00", 650),
                           ("TN04", "22:30", 750), ("TN05", "9:00", 650), ("TN06", "08:00", 120)]:
    system.add_bus(Bus(number, "Chennai", "Madurai", "20-12-2099", time, fare, 2, 2))

def cheapest(k):
    return [bus.bus_number for bus in system.cheapest_buses(k)]

check("k = 1 is the cheapest bus", cheapest(1), ["TN06"])
check("ties are in departure order", cheapest(4), ["TN06", "TN05", "TN01", "TN03"])
check("a tie at the cut-off keeps the earlier buses", cheapest(3), ["TN06", "TN05", "TN01"])
check("k larger than the number of buses gives all of them", cheapest(99), ["TN06", "TN05", "TN01", "TN03", "TN04", "TN02"])
check("every k matches sorting them all", all(system.cheapest_buses(k) == sorted(system.buses, key=system.SORT_KEYS["fare"])[:k] for k in range(1, 8)), True)
check("the display order is unchanged", [bus.bus_number for bus in system.buses], ["TN01", "TN02", "TN03", "TN04", "TN05", "TN06"])
system.get_bus("TN06").departure = datetime.now() - timedelta(minutes=1)
check("a departed bus is left out", cheapest(2), ["TN05", "TN01"])
check("k below 1 is rejected", [error_name(system.cheapest_buses, k) for k in (0, -1)], ["ValueError", "ValueError"])
check("k must be a whole number", [error_name(system.cheapest_buses, k) for k in ("3", 2.5, True)], ["TypeError"] * 3)

# --- Route graph tests ---
print()
system = BusTicketBooking()
check("no buses gives an empty graph", system.build_route_graph(), {})
for number, source, destination, date in [("TN01", "Chennai", "Madurai", "20-12-2099"),
                                          ("TN04", "CHENNAI", "Coimbatore", "20-12-2099"),
                                          ("TN07", " chennai ", "Trichy", "21-12-2099"),
                                          ("TN12", "Trichy", "MADURAI", "21-12-2099"),
                                          ("TN05", "Madurai", "Chennai", "22-12-2099"),
                                          ("TN08", "Chennai", "Madurai", "23-12-2099")]:
    system.add_bus(Bus(number, source, destination, date, "21:00", 650, 2, 2))

def graph_numbers():
    # The same graph with bus numbers instead of Bus objects, so it is easy to compare.
    return {city: [(to, bus.bus_number) for to, bus in edges] for city, edges in system.build_route_graph().items()}

expected = {"chennai": [("madurai", "TN01"), ("coimbatore", "TN04"), ("trichy", "TN07"), ("madurai", "TN08")],
            "trichy": [("madurai", "TN12")],
            "madurai": [("chennai", "TN05")]}
check("every bus is an edge, under normalised city names", graph_numbers(), expected)
check("edges are one-way", "chennai" in [to for to, _ in system.build_route_graph()["trichy"]], False)
check("a city no bus leaves from has no key", "coimbatore" in system.build_route_graph(), False)
check("an edge holds the Bus itself", system.build_route_graph()["trichy"][0][1] is system.get_bus("TN12"), True)

system.build_route_graph()["chennai"].clear()
check("changing a returned graph doesn't affect the system", graph_numbers(), expected)
system.add_bus(Bus("TN20", "Coimbatore", "Salem", "20-12-2099", "21:00", 300, 2, 2))
check("a new bus is in the next graph", graph_numbers()["coimbatore"], [("salem", "TN20")])

system.get_bus("TN04").departure = datetime.now() - timedelta(minutes=1)     # leaves with no call to the system
system.get_bus("TN12").departure = datetime.now() - timedelta(minutes=1)
check("a departed bus is skipped", graph_numbers()["chennai"], [("madurai", "TN01"), ("trichy", "TN07"), ("madurai", "TN08")])
check("a city whose only bus has departed has no key", "trichy" in graph_numbers(), False)

# --- Route search tests (BFS and Dijkstra) ---
print()

def make_network(*routes):
    system = BusTicketBooking()
    for number, source, destination, fare in routes:
        system.add_bus(Bus(number, source, destination, "20-12-2099", "21:00", fare, 2, 2))
    return system

def numbers(buses):
    return [bus.bus_number for bus in buses]

def cheapest_numbers(system, source, destination):
    buses, total = system.cheapest_route(source, destination)
    return numbers(buses), total

system = make_network(("TN01", "Chennai", "Madurai", 900), ("TN05", "Madurai", "Chennai", 650),
                      ("TN07", "Chennai", "Trichy", 300), ("TN12", "Trichy", "Madurai", 200),
                      ("TN13", "Trichy", "Madurai", 150), ("TN14", "Madurai", "Theni", 100),
                      ("TN15", "Salem", "Erode", 120))
check("BFS takes the direct bus", numbers(system.fewest_changes("Chennai", "Madurai")), ["TN01"])
check("Dijkstra takes two cheaper buses", cheapest_numbers(system, "Chennai", "Madurai"), (["TN07", "TN13"], 450))
check("BFS path is in travel order", numbers(system.fewest_changes("Chennai", "Theni")), ["TN01", "TN14"])
check("Dijkstra path is in travel order", cheapest_numbers(system, "Chennai", "Theni"), (["TN07", "TN13", "TN14"], 550))
check("city names are normalised", (numbers(system.fewest_changes(" CHENNAI", "madurai ")), cheapest_numbers(system, " CHENNAI", "madurai ")),
      (["TN01"], (["TN07", "TN13"], 450)))
check("no route, and a loop doesn't run forever", (system.fewest_changes("Chennai", "Erode"), system.cheapest_route("Chennai", "Erode")), ([], ([], 0)))
check("edges can't be used backwards", (system.fewest_changes("Theni", "Madurai"), system.cheapest_route("Theni", "Madurai")), ([], ([], 0)))
check("an unknown city has no route", (system.fewest_changes("Nowhere", "Madurai"), system.cheapest_route("Madurai", "Nowhere")), ([], ([], 0)))
for search in (system.fewest_changes, system.cheapest_route):
    check(f"{search.__name__}: same city is rejected", error_name(search, "Chennai", " chennai"), "ValueError")
    check(f"{search.__name__}: cities must be text", error_name(search, "Chennai", 5), "TypeError")

system.get_bus("TN13").departure = datetime.now() - timedelta(minutes=1)
check("a departed bus is not used", cheapest_numbers(system, "Chennai", "Madurai"), (["TN07", "TN12"], 500))

system = make_network(("TN01", "A", "B", 500), ("TN02", "A", "C", 100), ("TN03", "C", "B", 100), ("TN04", "B", "D", 50))
check("a cheaper way found later replaces the first one", cheapest_numbers(system, "A", "D"), (["TN02", "TN03", "TN04"], 250))
system = make_network(("TN01", "A", "B", 0), ("TN02", "B", "A", 0), ("TN03", "B", "C", 0))
check("free buses in a loop still finish", cheapest_numbers(system, "A", "C"), (["TN01", "TN03"], 0))

# The network from the test plan
system = make_network(("TN01", "Chennai", "Madurai", 900), ("TN02", "Chennai", "Trichy", 300), ("TN03", "Trichy", "Madurai", 250),
                      ("TN04", "Madurai", "Chennai", 650), ("TN05", "Salem", "Erode", 120))
check("plan: fewest changes is the direct bus", numbers(system.fewest_changes("Chennai", "Madurai")), ["TN01"])
check("plan: cheapest is via Trichy", cheapest_numbers(system, "Chennai", "Madurai"), (["TN02", "TN03"], 550))
# No direct bus, but the reverse bus to Chennai connects to Trichy.
check("plan: Madurai to Trichy goes through Chennai", (numbers(system.fewest_changes("Madurai", "Trichy")), cheapest_numbers(system, "Madurai", "Trichy")),
      (["TN04", "TN02"], (["TN04", "TN02"], 950)))
check("plan: not connected, and the cycle still finishes", (system.fewest_changes("Chennai", "Erode"), system.cheapest_route("Chennai", "Erode")), ([], ([], 0)))
check("plan: no route in the reverse direction", (system.fewest_changes("Erode", "Salem"), system.cheapest_route("Erode", "Salem")), ([], ([], 0)))

# --- Phase 11 menu tests ---
print()
system = BusTicketBooking()
check("cheapest buses with no buses is explained", "No buses available." in customer("7", "3"), True)
load_sample_data(system)
printed = customer("7", "0", "abc", "3")
check("cheapest buses: a bad number is asked again, then 3 are listed", [line.split(" | ")[0] for line in printed.splitlines() if " | " in line],
      ["1. Bus TN06", "2. Bus TN22", "3. Bus TN21"])
printed = customer("8", " chennai ", "MADURAI")
check("plan a route shows both answers", [line for line in printed.splitlines() if "total" in line],
      ["Fewest buses: 1 bus(es), total ₹650", "Cheapest: 2 bus(es), total ₹550"])
check("the route's buses are in travel order", printed.index("1. Bus TN21") < printed.index("2. Bus TN22"), True)
check("it says arrival times aren't known", "Arrival times aren't stored" in printed, True)
check("the sample connection can be caught", "Not possible" in printed, False)
check("a direct route has no connection warning", "Arrival times" in customer("8", "Salem", "Erode"), False)
check("no route is explained", "No route found" in customer("8", "Chennai", "Erode"), True)
check("the same city twice is an error, not a crash", "Sorry: Source and destination cannot be the same" in customer("8", "Chennai", "chennai"), True)
system.get_bus("TN22").departure = system.get_bus("TN21").departure - timedelta(hours=1)
check("a second bus that leaves first is pointed out", "Not possible as shown: TN22 leaves before TN21 can arrive." in customer("8", "Chennai", "Madurai"), True)
