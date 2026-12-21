from collections import deque
from datetime import datetime

class Passenger:
    VALID_GENDERS = ("Male", "Female", "Other")

    def __init__(self, name, age, gender, phone_number):
        self.name = name.strip()
        self.age = age
        self.gender = gender.strip().capitalize()
        self.phone_number = phone_number.strip()
        self._validate()

    def _validate(self):
        if not self.name:
            raise ValueError("Name must be entered")
        if not isinstance(self.age, int) or isinstance(self.age, bool):
            raise TypeError("Age must be a whole number")
        if not 0 < self.age <= 120:
            raise ValueError("Age must be between 1 and 120")
        if len(self.phone_number) != 10 or not self.phone_number.isdigit():
            raise ValueError("Phone number must be exactly 10 digits")
        if self.gender not in Passenger.VALID_GENDERS:
            raise ValueError(f"Gender must be one of: {', '.join(Passenger.VALID_GENDERS)}")

    def __str__(self):
        return f"{self.name} | Age: {self.age} | {self.gender} | Phone: {self.phone_number}"

class Bus:
    AVAILABLE = "AVAILABLE"
    BOOKED = "BOOKED"
    MAX_SEATS_PER_ROW = 26
    DATE_FORMAT = "%d-%m-%Y"                # e.g. "20-12-2026"
    DEPARTURE_FORMAT = DATE_FORMAT + " %H:%M"   # e.g. "20-12-2026 21:00"

    def __init__(self, bus_number, source, destination, departure_date, departure_time, fare, rows, seats_per_row):
        self.bus_number = bus_number.strip().upper()   # stored as "TN01"; get_bus does the same
        self.source = source.strip()
        self.destination = destination.strip()
        # One datetime holds both parts, so buses can be compared and sorted by it.
        # strptime raises ValueError for impossible values such as "31-02-2026" or "25:00".
        self.departure = datetime.strptime(f"{departure_date} {departure_time}", Bus.DEPARTURE_FORMAT)
        self.fare = fare
        self.rows = rows
        self.seats_per_row = seats_per_row
        self._validate()

        # 2D grid: seats[row][col]. The comprehension builds a separate list for each
        # row; [[...] * n] * rows would make every row the same list object.
        self.seats = [[Bus.AVAILABLE] * self.seats_per_row for _ in range(self.rows)]
        self.available_seats = self.total_seats
        self.waiting_list = deque()                  

    @property
    def total_seats(self):
        return self.rows * self.seats_per_row

    def _validate(self):
        if not self.bus_number:
            raise ValueError("Bus number must be entered")
        if not self.source or not self.destination:
            raise ValueError("Source and destination must be entered")
        if self.source.lower() == self.destination.lower():
            raise ValueError("Source and destination cannot be the same")
        if not isinstance(self.fare, (int, float)) or isinstance(self.fare, bool):
            raise TypeError("Fare must be a number")
        if self.fare < 0:
            raise ValueError("Fare must be a non-negative number")
        for value in (self.rows, self.seats_per_row):
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError("Rows and seats per row must be whole numbers")
        if self.rows <= 0 or self.seats_per_row <= 0:
            raise ValueError("Rows and seats per row must be positive integers")
        if self.seats_per_row > Bus.MAX_SEATS_PER_ROW:
            raise ValueError(f"Seats per row cannot exceed {Bus.MAX_SEATS_PER_ROW} (A-Z)")

    def label_to_index(self, label):
        # "3D" -> (2, 3). Everything before the last character is the row number
        # (so "10A" works), and the last character is the column letter.
        if not isinstance(label, str):
            raise TypeError("Seat label must be text, e.g. '3D'")
        label = label.strip().upper()
        if len(label) < 2 or not label[:-1].isdecimal() or not "A" <= label[-1] <= "Z":
            raise ValueError(f"Invalid seat label {label!r}: expected a row number then a letter, e.g. 3D")

        row = int(label[:-1]) - 1            # labels count from 1, indexes from 0
        col = ord(label[-1]) - ord("A")      # reverse of chr(ord("A") + i) in display_seats
        if not 0 <= row < self.rows or not 0 <= col < self.seats_per_row:
            raise ValueError(f"Seat {label} does not exist on bus {self.bus_number}")
        return row, col

    def index_to_label(self, row, col):
        # (2, 3) -> "3D". The bounds check stops seats that don't exist from getting labels.
        if not 0 <= row < self.rows or not 0 <= col < self.seats_per_row:
            raise IndexError(f"No seat at row {row}, column {col}")
        return f"{row + 1}{chr(ord('A') + col)}"

    def is_available(self, label):
        row, col = self.label_to_index(label)
        return self.seats[row][col] == Bus.AVAILABLE

    def book_seat(self, label):
        # Check first, then change: a failed booking must leave the grid and counter untouched.
        # A full bus needs no separate check, because every label would already be booked.
        row, col = self.label_to_index(label)
        seat = self.index_to_label(row, col)          # normalised, e.g. " 3b " -> "3B"
        if self.seats[row][col] == Bus.BOOKED:
            raise ValueError(f"Seat {seat} is already booked")
        self.seats[row][col] = Bus.BOOKED
        self.available_seats -= 1
        return seat                                   # Phase 6's Ticket will need it

    def free_seat(self, label):
        row, col = self.label_to_index(label)
        seat = self.index_to_label(row, col)
        if self.seats[row][col] != Bus.BOOKED:
            raise ValueError(f"Seat {seat} is not booked")
        self.seats[row][col] = Bus.AVAILABLE
        self.available_seats += 1
        return seat

    def display_seats(self):
        # Header: the first seats_per_row capital letters (65 is ord("A")).
        letters = [chr(ord("A") + i) for i in range(self.seats_per_row)]

        # Row labels share one width so rows 9 and 10 line up. Minimum 2 matches the target layout.
        width = max(2, len(str(self.rows)))

        # Each seat is "[ ]" (3 chars) followed by a space, so letters go 3 spaces apart.
        # The leading spaces cover the label, two gap spaces and the "[" before the letter.
        print(" " * (width + 3) + "   ".join(letters))

        for row_number, row in enumerate(self.seats, start=1):
            cells = ["[X]" if seat == Bus.BOOKED else "[ ]" for seat in row]
            print(f"{row_number:>{width}}  " + " ".join(cells))

    def __str__(self):
        return (f"Bus {self.bus_number} | {self.source} -> {self.destination} | "
                f"Departs: {self.departure.strftime('%d %b %Y, %H:%M')} | Fare: {self.fare} | "
                f"Available: {self.available_seats}/{self.total_seats}")


class Ticket:
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    counter = 1000

    def __init__(self, passenger, bus, seat_label):
        # Validate everything first, so a rejected ticket doesn't use up an ID.
        if not isinstance(passenger, Passenger):
            raise TypeError("passenger must be a Passenger")
        if not isinstance(bus, Bus):
            raise TypeError("bus must be a Bus")
        row, col = bus.label_to_index(seat_label)     # raises if the seat doesn't exist

        self.passenger = passenger
        self.bus = bus
        self.seat_label = bus.index_to_label(row, col)   # normalised, e.g. " 1a " -> "1A"
        self.fare = bus.fare         # copy the price paid, so later fare changes don't affect it

        # Ticket.counter, not self.counter: self.counter += 1 would read the class value
        # but store the result on this one object, so every ticket would be TKT1001.
        Ticket.counter += 1
        self.ticket_id = f"TKT{Ticket.counter}"
        
        self.booking_time = datetime.now()
        self.status = Ticket.CONFIRMED

    def cancel(self):
        if self.status == Ticket.CANCELLED:
            raise ValueError(f"Ticket {self.ticket_id} is already cancelled")
        self.status = Ticket.CANCELLED

    def __str__(self):
        return (f"{self.ticket_id} | {self.passenger.name} | "
                f"{self.bus.bus_number} {self.bus.source} → {self.bus.destination} | "
                f"Seat {self.seat_label} | ₹{self.fare} | {self.status}")


def merge(left, right, key):
    # Both lists are already sorted by key, so the smallest remaining bus is always at left[i] or right[j].
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):    # <= not <: on a tie the left bus stays first (stable)
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    # One list has run out; the rest of the other is already sorted. One of these adds nothing.
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def merge_sort(buses, key):
    # key is a function: it takes a bus and returns the value to compare, as in sorted(..., key=...).
    if len(buses) <= 1:                      # base case: nothing to sort, so stop splitting
        return buses
    mid = len(buses) // 2
    return merge(merge_sort(buses[:mid], key), merge_sort(buses[mid:], key), key)


class BusTicketBooking:
    # sort_by option -> key function for merge_sort
    SORT_KEYS = {
        "time": lambda bus: bus.departure,
        "fare": lambda bus: (bus.fare, bus.departure),   # same fare: earlier bus first
    }

    def __init__(self):
        self.buses = []              # keeps the order buses were added, for displaying
        self.buses_by_number = {}    # bus_number -> Bus, for O(1) lookup
        self.tickets = {}            # ticket_id -> Ticket
        self.trip_index = {}         # (source, destination, date) -> [Bus, ...]

    @staticmethod
    def _trip_key(source, destination, date):
        # The one place that builds keys, so adding and looking up always normalise the same way.
        # A tuple is hashable, so it can be a dict key; a list can't.
        return source.strip().lower(), destination.strip().lower(), date

    def add_bus(self, bus):
        if not isinstance(bus, Bus):
            raise TypeError("bus must be a Bus")
        if bus.bus_number in self.buses_by_number:
            raise ValueError(f"Bus {bus.bus_number} already exists")
        self.buses.append(bus)
        self.buses_by_number[bus.bus_number] = bus

        # .date() drops the time, so the 21:00 and 23:00 buses share a key.
        # setdefault stores [] the first time a key appears, then returns the list either way.
        key = self._trip_key(bus.source, bus.destination, bus.departure.date())
        self.trip_index.setdefault(key, []).append(bus)

    def get_bus(self, bus_number):
        # Normalise the same way Bus does, so " tn01" finds "TN01".
        if not isinstance(bus_number, str):
            raise TypeError("Bus number must be text, e.g. 'TN01'")
        bus_number = bus_number.strip().upper()
        bus = self.buses_by_number.get(bus_number)    # one lookup; None if missing
        if bus is None:
            raise ValueError(f"Bus {bus_number} not found")
        return bus

    def search_by_route(self, source, destination):
        # Linear search, O(n): any bus could match, so every bus has to be checked.
        if not isinstance(source, str) or not isinstance(destination, str):
            raise TypeError("Source and destination must be text")
        source = source.strip().lower()
        destination = destination.strip().lower()

        matches = []
        for bus in self.buses:
            if bus.source.lower() == source and bus.destination.lower() == destination:
                matches.append(bus)
        return matches                                # empty list means none found

    def search_trips(self, source, destination, date, sort_by="time"):
        if not all(isinstance(value, str) for value in (source, destination, date)):
            raise TypeError("Source, destination and date must be text")
        # Checked before the lookup, so a bad sort_by is an error even when no trips match.
        if sort_by not in self.SORT_KEYS:
            raise ValueError(f"sort_by must be one of: {', '.join(self.SORT_KEYS)}")
        travel_date = datetime.strptime(date.strip(), Bus.DATE_FORMAT).date()   # ValueError if invalid

        # get, not setdefault: a search must not add empty keys to the index.
        trips = self.trip_index.get(self._trip_key(source, destination, travel_date), [])
        # Sort a copy, for the same reason as in sort_by_fare: a list of one comes back as it is.
        return merge_sort(trips[:], key=self.SORT_KEYS[sort_by])

    def sort_by_fare(self):
        # Merge sort, O(n log n). Sort a copy: merge_sort returns a list of 0 or 1 items
        # as it is, which would hand the caller self.buses itself.
        return merge_sort(self.buses[:], key=lambda bus: bus.fare)

    def search_by_max_fare(self, budget):
        if not isinstance(budget, (int, float)) or isinstance(budget, bool):
            raise TypeError("Budget must be a number")
        buses = self.sort_by_fare()

        # Binary search for a boundary, not an exact match: the last bus with fare <= budget.
        low, high = 0, len(buses) - 1
        last = -1                                     # best position so far; -1 means none found
        while low <= high:
            mid = (low + high) // 2
            if buses[mid].fare <= budget:
                last = mid                            # fits, but a later bus might fit too
                low = mid + 1
            else:
                high = mid - 1                        # too expensive, and so is everything after it
        return buses[:last + 1]                       # last = -1 gives buses[:0], which is []

    def view_all_buses(self):
        if not self.buses:
            print("No buses available")
        for bus in self.buses:
            print(bus)

    def book_ticket(self, bus_number, passenger, seat_label):
        bus = self.get_bus(bus_number)
        # Ticket checks this too, but only after book_seat has run, which would
        # leave the seat booked with no ticket. So check before touching the seat.
        if not isinstance(passenger, Passenger):
            raise TypeError("passenger must be a Passenger")
        seat = bus.book_seat(seat_label)
        ticket = Ticket(passenger, bus, seat)
        self.tickets[ticket.ticket_id] = ticket
        return ticket

    def cancel_ticket(self, ticket_id):
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise ValueError(f"Ticket {ticket_id} not found")
        # cancel() must come first: it rejects a ticket that is already cancelled, whose
        # seat may now belong to someone else. Freeing first would take their seat away.
        ticket.cancel()
        ticket.bus.free_seat(ticket.seat_label)
        return ticket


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
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4)
bus.display_seats()                      # all [ ]

print()
big_bus = Bus("TN02", "Chennai", "Coimbatore", "20-12-2026", "22:30", 800, 12, 4)
big_bus.book_seat("10A")
big_bus.display_seats()                  # rows 9 and 10+ should line up

print()
try:
    Bus("TN03", "A", "B", "20-12-2026", "10:00", 100, 2, 30)   # 30 > 26 letters, should be rejected
except ValueError as e:
    print("Validation Error:", e)

# --- Label conversion checkpoint ---
print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 12, 4)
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
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4)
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
small = Bus("TN04", "Salem", "Erode", "20-12-2026", "08:00", 120, 2, 2)
for label in ["1A", "1B", "2A", "2B"]:
    small.book_seat(label)
small.display_seats()
print("Available:", small.available_seats)        # 0
try_action(small.book_seat, "2B")                 # full bus -> already booked

# --- Ticket checkpoint ---
print()
bus = Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4)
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
tn01 = Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4)
system.add_bus(tn01)
system.add_bus(Bus("TN02", "Chennai", "Coimbatore", "20-12-2026", "22:30", 800, 12, 4))
try_call(system.add_bus, Bus("TN01", "Salem", "Erode", "20-12-2026", "08:00", 120, 2, 2))   # duplicate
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
try_call(system.add_bus, Bus(" tn01 ", "Salem", "Erode", "20-12-2026", "08:00", 120, 2, 2))   # duplicate
try_call(system.get_bus, 101)                     # not text

# --- Route search checkpoint ---
print()
system.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2026", "23:00", 700, 10, 4))
for route in [("Chennai", "Madurai"),                 # TN01 and TN03
              (" chennai ", "COIMBATORE"),            # TN02
              ("Madurai", "Chennai"),                 # [] (direction matters)
              ("Salem", "Erode")]:                    # []
    print(route, "->", [bus.bus_number for bus in system.search_by_route(*route)])
try_call(system.search_by_route, "Chennai", 101)      # not text

# --- Sort by fare checkpoint ---
print()
system.add_bus(Bus("TN05", "Salem", "Erode", "20-12-2026", "08:00", 120, 2, 2))
system.add_bus(Bus("TN06", "Chennai", "Trichy", "20-12-2026", "20:00", 700, 10, 4))   # same fare as TN03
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
print(Bus("TN07", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4))   # 20 Dec 2026, 21:00
for date, time in [("31-02-2026", "21:00"), ("20-12-2026", "25:00"), ("2026-12-20", "21:00"), ("20-12-2026", "")]:
    try:
        print("Created (unexpected!):", Bus("TN08", "Chennai", "Madurai", date, time, 650, 5, 4))
    except ValueError as e:
        print("Validation Error:", e)

early = Bus("TN09", "Chennai", "Madurai", "20-12-2026", "9:00", 650, 5, 4)
late = Bus("TN10", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4)
next_year = Bus("TN11", "Chennai", "Madurai", "01-01-2027", "06:00", 650, 5, 4)
print("As strings:  ", "9:00" < "21:00")                # False: compares "9" with "2"
print("As datetimes:", early.departure < late.departure < next_year.departure)   # True

# --- Trip index checkpoint ---
print()
trips = BusTicketBooking()
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Coimbatore", "20-12-2026", "22:30", 800, 12, 4))
trips.add_bus(Bus("TN03", " CHENNAI ", "madurai", "20-12-2026", "23:00", 700, 10, 4))   # same key as TN01
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2026", "21:00", 650, 5, 4))      # next day, new key
try_call(trips.add_bus, Bus("TN01", "Salem", "Erode", "20-12-2026", "08:00", 120, 2, 2))   # duplicate
for (source, destination, date), buses in trips.trip_index.items():
    print(f"({source}, {destination}, {date}) -> {[bus.bus_number for bus in buses]}")   # [TN01, TN03] [TN02] [TN04]
print("Keys:", len(trips.trip_index))                 # 3: the rejected duplicate was not indexed

# --- Merge sort key checkpoint ---
print()
sample = [
    Bus("TN01", "Chennai", "Madurai", "21-12-2026", "06:00", 650, 5, 4),
    Bus("TN02", "Chennai", "Madurai", "20-12-2026", "21:00", 800, 5, 4),
    Bus("TN03", "Chennai", "Madurai", "20-12-2026", "9:00", 650, 5, 4),     # same fare as TN01
    Bus("TN04", "Chennai", "Madurai", "20-12-2026", "21:00", 500, 5, 4),    # same departure as TN02
]
for name, key in [("fare", lambda b: b.fare),              # TN04 TN01 TN03 TN02
                  ("departure", lambda b: b.departure)]:   # TN03 TN02 TN04 TN01
    result = merge_sort(sample, key=key)
    print(f"By {name}:", [b.bus_number for b in result], "| matches sorted():", result == sorted(sample, key=key))

# --- Trip search checkpoint ---
print()
trips = BusTicketBooking()
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2026", "23:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Madurai", "20-12-2026", "9:00", 800, 5, 4))
trips.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2026", "21:00", 500, 5, 4))
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2026", "06:00", 400, 5, 4))   # next day
for args in [("Chennai", "Madurai", "20-12-2026"),                   # by time: TN02 TN03 TN01
             (" chennai ", "MADURAI", " 20-12-2026 ", "fare"),       # by fare: TN03 TN01 TN02
             ("Chennai", "Madurai", "21-12-2026"),                   # TN04
             ("Madurai", "Chennai", "20-12-2026"),                   # [] (direction matters)
             ("Chennai", "Madurai", "25-12-2026")]:                  # [] (no trips that day)
    print(args, "->", [bus.bus_number for bus in trips.search_trips(*args)])

try_call(trips.search_trips, "Chennai", "Madurai", "31-02-2026")              # no such date
try_call(trips.search_trips, "Chennai", "Madurai", "20-12-2026", "seats")     # bad sort_by
try_call(trips.search_trips, "Madurai", "Chennai", "20-12-2026", "seats")     # still an error with no trips
try_call(trips.search_trips, "Chennai", 101, "20-12-2026")                    # not text

trips.search_trips("Chennai", "Madurai", "21-12-2026").clear()                # must not empty the index
print("TN04 still found:", len(trips.search_trips("Chennai", "Madurai", "21-12-2026")) == 1)   # True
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
trips.add_bus(Bus("TN01", "Chennai", "Madurai", "20-12-2026", "21:00", 650, 5, 4))
trips.add_bus(Bus("TN02", "Chennai", "Madurai", "20-12-2026", "23:00", 500, 5, 4))
trips.add_bus(Bus("TN03", "Chennai", "Madurai", "20-12-2026", "9:00", 650, 5, 4))    # same fare as TN01, but earlier
trips.add_bus(Bus("TN04", "Chennai", "Madurai", "21-12-2026", "06:00", 400, 5, 4))   # same route, next day

def found(*args):
    return [bus.bus_number for bus in trips.search_trips(*args)]

check("20th returns only its buses, 9:00 before 21:00", found("Chennai", "Madurai", "20-12-2026"), ["TN03", "TN01", "TN02"])
check("21st returns only its bus", found("Chennai", "Madurai", "21-12-2026"), ["TN04"])
check("fare: cheapest first, ties in time order", found("Chennai", "Madurai", "20-12-2026", "fare"), ["TN02", "TN03", "TN01"])
check("case and spaces are ignored", found(" CHENNAI ", "madurai", "20-12-2026"), ["TN03", "TN01", "TN02"])
check("missing route returns []", found("Salem", "Erode", "20-12-2026"), [])
check("missing date returns []", found("Chennai", "Madurai", "25-12-2026"), [])
check("bad date raises ValueError", error_name(trips.search_trips, "Chennai", "Madurai", "31-02-2026"), "ValueError")
check("bad sort_by raises ValueError", error_name(trips.search_trips, "Chennai", "Madurai", "20-12-2026", "seats"), "ValueError")
