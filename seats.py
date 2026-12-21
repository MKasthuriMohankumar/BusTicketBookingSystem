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

def make_passengers(details):
    # [(name, age, gender, phone), ...] -> [Passenger, ...], in the same order.
    # Stops at the first invalid one, so the caller gets a full list or an error, never part of a list.
    passengers = []
    for position, detail in enumerate(details, start=1):     # people count from 1
        try:
            name, age, gender, phone_number = detail         # inside try: a missing field is reported too
            passengers.append(Passenger(name, age, gender, phone_number))
        except (ValueError, TypeError, AttributeError) as e:   # AttributeError: a name of None has no strip()
            # Always a ValueError, so callers have one type to catch. "from e" keeps the original error.
            raise ValueError(f"Passenger {position}: {e}") from e
    return passengers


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

    def has_departed(self):
        return self.departure <= datetime.now()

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
        self.booking = None          # set by Booking; stays None for a ticket from book_ticket

    def cancel(self):
        if self.status == Ticket.CANCELLED:
            raise ValueError(f"Ticket {self.ticket_id} is already cancelled")
        self.status = Ticket.CANCELLED

    def __str__(self):
        return (f"{self.ticket_id} | {self.passenger.name} | "
                f"{self.bus.bus_number} {self.bus.source} → {self.bus.destination} | "
                f"Seat {self.seat_label} | ₹{self.fare} | {self.status}")


class Booking:
    # One purchase: a group of tickets on the same bus, one ticket per seat and passenger.
    PENDING_PAYMENT = "PENDING_PAYMENT"      # seats are held while the customer pays
    CONFIRMED = "CONFIRMED"
    PAYMENT_FAILED = "PAYMENT_FAILED"        # seats have been released

    # State machine: status -> the statuses it may move to. An empty set means a final state.
    # set(), not {}: {} is an empty dict.
    ALLOWED_MOVES = {
        PENDING_PAYMENT: {CONFIRMED, PAYMENT_FAILED},
        CONFIRMED: set(),                    # Phase 9 adds cancelling
        PAYMENT_FAILED: set(),
    }
    counter = 5000

    def __init__(self, tickets):
        # Validate everything first, so a rejected booking doesn't use up an ID (same as Ticket).
        tickets = tuple(tickets)     # own copy: later changes to the caller's list can't affect it
        if not tickets:
            raise ValueError("A booking needs at least one ticket")
        seats = set()
        for ticket in tickets:
            if not isinstance(ticket, Ticket):
                raise TypeError("tickets must contain only Ticket objects")
            if ticket.status != Ticket.CONFIRMED:
                raise ValueError(f"Ticket {ticket.ticket_id} is not confirmed")
            if ticket.bus is not tickets[0].bus:
                raise ValueError("All tickets in a booking must be for the same bus")
            if ticket.seat_label in seats:
                raise ValueError(f"Seat {ticket.seat_label} appears more than once")
            seats.add(ticket.seat_label)

        self.tickets = tickets
        self.bus = tickets[0].bus
        Booking.counter += 1         # Booking.counter, not self.counter: see Ticket
        self.booking_id = f"BKG{Booking.counter}"
        self.status = Booking.PENDING_PAYMENT    # the starting state; after this, only _move_to sets it
        self.payment = None          # the successful Payment, set by BusTicketBooking.pay
        for ticket in tickets:
            ticket.booking = self    # so cancel_ticket can check whether it has been paid for

    def _move_to(self, new_status):
        # Every status change goes through here, so an illegal move can't slip past. O(1): dict, then set.
        if new_status not in Booking.ALLOWED_MOVES[self.status]:
            raise ValueError(f"Booking {self.booking_id} cannot move from {self.status} to {new_status}")
        self.status = new_status

    def confirm_payment(self):
        self._move_to(Booking.CONFIRMED)

    def fail_payment(self):
        # Payment failed, or the customer gave up. _move_to must come first: it rejects a booking
        # that is already paid or failed, before any seat is touched.
        self._move_to(Booking.PAYMENT_FAILED)
        for ticket in self.tickets:
            # Skip a ticket cancelled on its own earlier: its seat may now belong to someone else.
            if ticket.status == Ticket.CONFIRMED:
                ticket.cancel()
                self.bus.free_seat(ticket.seat_label)

    @property
    def total_fare(self):
        # Adds the fares stored on the tickets, not bus.fare, so later fare changes don't affect it.
        # Cancelled tickets still count: this is the price of the purchase, not the refund due.
        return sum(ticket.fare for ticket in self.tickets)

    def __len__(self):
        return len(self.tickets)

    def __str__(self):
        lines = [f"{self.booking_id} | {len(self)} ticket(s) | Total: ₹{self.total_fare} | {self.status}"]
        lines += [f"  {ticket}" for ticket in self.tickets]
        return "\n".join(lines)


class Payment:
    # Simulated only: method is just a label. Never store card numbers, UPI IDs or PINs here.
    VALID_METHODS = ("UPI", "Card", "Net Banking")
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    counter = 7000

    def __init__(self, booking, method):
        # Validate everything first, so a rejected payment doesn't use up an ID (same as Ticket).
        if not isinstance(booking, Booking):
            raise TypeError("booking must be a Booking")
        if booking.status != Booking.PENDING_PAYMENT:
            raise ValueError(f"Booking {booking.booking_id} is not waiting for payment ({booking.status})")
        self.method = self._clean_method(method)

        self.booking = booking
        # Read from the booking, not a parameter: the caller must not be able to choose the price.
        # Copied, so this stays a record of what was charged at the time.
        self.amount = booking.total_fare
        Payment.counter += 1         # Payment.counter, not self.counter: see Ticket
        self.payment_id = f"PAY{Payment.counter}"
        self.payment_time = datetime.now()
        self.status = Payment.PENDING

    @staticmethod
    def _clean_method(method):
        # " upi " -> "UPI". Compared in lower case, as capitalize() would turn "UPI" into "Upi".
        if not isinstance(method, str):
            raise TypeError("Payment method must be text, e.g. 'UPI'")
        for valid in Payment.VALID_METHODS:
            if method.strip().lower() == valid.lower():
                return valid
        # Don't repeat the input in the message: someone might have typed a card number.
        raise ValueError(f"Payment method must be one of: {', '.join(Payment.VALID_METHODS)}")

    def __str__(self):
        return (f"{self.payment_id} | {self.booking.booking_id} | ₹{self.amount} | {self.method} | "
                f"{self.payment_time.strftime('%d %b %Y, %H:%M')} | {self.status}")


def format_e_ticket(booking):
    # Returns the text and leaves printing to the caller, so tests can check it.
    if not isinstance(booking, Booking):
        raise TypeError("booking must be a Booking")
    if booking.status != Booking.CONFIRMED:
        raise ValueError(f"Booking {booking.booking_id} has no e-ticket: its status is {booking.status}")
    if booking.payment is None:      # confirmed directly instead of through BusTicketBooking.pay
        raise ValueError(f"Booking {booking.booking_id} has no payment recorded")

    bus, payment, tickets = booking.bus, booking.payment, booking.tickets
    # The name column fits the longest name; the others have a known size.
    name_width = max(len("Name"), *(len(ticket.passenger.name) for ticket in tickets))

    def table_row(ticket_id, seat, name, age, gender, fare, status):
        # One place sets the widths, so the header and the rows can't get out of line. < left, > right.
        return f"{ticket_id:<9} {seat:<5} {name:<{name_width}} {age:>4}  {gender:<7} {fare:>8}  {status}"

    header = table_row("Ticket", "Seat", "Name", "Age", "Gender", "Fare", "Status")
    # Status is shown so that a ticket cancelled later can't pass for a valid one.
    rows = [table_row(ticket.ticket_id, ticket.seat_label, ticket.passenger.name, ticket.passenger.age,
                      ticket.passenger.gender, f"₹{ticket.fare}", ticket.status) for ticket in tickets]
    # len("CANCELLED") covers the longest status, whichever ones appear.
    line_width = len(header) - len("Status") + len("CANCELLED")
    line = "-" * line_width
    return "\n".join([
        "=" * line_width,
        f"{'E-TICKET':^{line_width}}".rstrip(),
        "=" * line_width,
        f"{'Booking ID':<14}: {booking.booking_id}",
        f"{'Payment':<14}: {payment.payment_id} ({payment.method})",
        f"{'Bus':<14}: {bus.bus_number}",
        f"{'Route':<14}: {bus.source} → {bus.destination}",
        f"{'Departure':<14}: {bus.departure.strftime('%d %b %Y, %H:%M')}",
        f"{'Contact phone':<14}: {tickets[0].passenger.phone_number}",   # the first passenger's
        f"{'Booked on':<14}: {tickets[0].booking_time.strftime('%d %b %Y, %H:%M')}",
        line,
        header,
        line,
        *rows,
        line,
        f"{'Total paid':<14}: ₹{payment.amount}",
        "=" * line_width,
    ])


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


class Stack:
    # Last in, first out. The top is the END of the list, so push and pop never shift other items.
    # At the front, insert(0, x) and pop(0) would have to move every item: O(n).

    def __init__(self):
        self._items = []             # leading _ : use the methods, don't touch the list directly

    def push(self, item):
        self._items.append(item)     # O(1) amortised: now and then the list has to grow

    def pop(self):
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack")
        return self._items.pop()     # no index = last item, O(1)

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty stack")
        return self._items[-1]       # look at the top without removing it

    def is_empty(self):
        return len(self._items) == 0

    def __len__(self):
        return len(self._items)      # O(1): a list stores its length, it doesn't count

    def to_list(self):
        return self._items[:]        # oldest first, O(n); a copy, so the caller can't change the stack


class SeatSelection:
    # One customer choosing seats on one bus. Picks are only a choice: nothing is booked here.

    def __init__(self, bus):
        if not isinstance(bus, Bus):
            raise TypeError("bus must be a Bus")
        self.bus = bus
        self._picks = Stack()        # remembers the order, so undo knows the latest pick
        self._picked = set()         # same seats, for an O(1) "already picked?" check

    def pick(self, label):
        # Check first, then change: a rejected pick must not reach the stack, or undo would pop it.
        row, col = self.bus.label_to_index(label)     # raises if the seat doesn't exist
        seat = self.bus.index_to_label(row, col)      # normalised, so " 1a " and "1A" are the same pick
        if not self.bus.is_available(seat):
            raise ValueError(f"Seat {seat} is already booked")
        if seat in self._picked:
            raise ValueError(f"Seat {seat} is already picked")
        self._picks.push(seat)
        self._picked.add(seat)
        return seat

    def undo(self):
        if self._picks.is_empty():
            raise ValueError("No seat picks to undo")
        seat = self._picks.pop()     # last in, first out: always the most recent pick
        self._picked.remove(seat)    # keep both in step, so the seat can be picked again
        return seat

    def seats(self):
        return self._picks.to_list()     # in the order they were picked

    def __len__(self):
        return len(self._picks)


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
        self.bookings = {}           # booking_id -> Booking
        self.payments = {}           # payment_id -> Payment, failed ones included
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

    @staticmethod
    def _check_not_departed(bus):
        if bus.has_departed():
            raise ValueError(f"Bus {bus.bus_number} has already departed")

    def book_ticket(self, bus_number, passenger, seat_label):
        bus = self.get_bus(bus_number)
        self._check_not_departed(bus)
        # Ticket checks this too, but only after book_seat has run, which would
        # leave the seat booked with no ticket. So check before touching the seat.
        if not isinstance(passenger, Passenger):
            raise TypeError("passenger must be a Passenger")
        seat = bus.book_seat(seat_label)
        ticket = Ticket(passenger, bus, seat)
        self.tickets[ticket.ticket_id] = ticket
        return ticket

    def book_selection(self, selection, passengers):
        # All or nothing: books every picked seat, or leaves the bus exactly as it was.
        # The booking starts as PENDING_PAYMENT: its seats are held until pay() settles it.
        # passengers[0] gets the first seat picked, passengers[1] the second, and so on.
        if not isinstance(selection, SeatSelection):
            raise TypeError("selection must be a SeatSelection")
        bus = selection.bus
        if self.get_bus(bus.bus_number) is not bus:
            raise ValueError(f"Bus {bus.bus_number} in the selection is not the one in this system")
        self._check_not_departed(bus)
        seats = selection.seats()
        passengers = list(passengers)
        if not seats:
            raise ValueError("No seats picked")
        if len(passengers) != len(seats):
            raise ValueError(f"{len(seats)} seat(s) picked but {len(passengers)} passenger(s) given")
        if not all(isinstance(passenger, Passenger) for passenger in passengers):
            raise TypeError("passengers must contain only Passenger objects")

        booked = Stack()             # only the seats THIS call has booked, so only those are released
        try:
            for seat in seats:
                booked.push(bus.book_seat(seat))      # raises if someone else took it since the pick
            # Tickets come after all the seats, so a seat that fails uses up no ticket IDs.
            tickets = [Ticket(passenger, bus, seat) for passenger, seat in zip(passengers, seats)]
            booking = Booking(tickets)
        except Exception:
            while not booked.is_empty():              # rollback: undo the newest step first
                bus.free_seat(booked.pop())
            raise                                     # the caller must still hear that it failed

        # Saved only now that everything has worked, so there is nothing to remove on failure.
        for ticket in tickets:
            self.tickets[ticket.ticket_id] = ticket
        self.bookings[booking.booking_id] = booking
        return booking

    def pay(self, booking_id, method, confirm):
        # Simulated payment: confirm=True means it went through, False means it failed or was cancelled.
        booking = self.bookings.get(booking_id)       # one lookup, O(1)
        if booking is None:
            raise ValueError(f"Booking {booking_id} not found")
        # Must be a real bool: text such as "no" counts as true in an if, so it would confirm the payment.
        if not isinstance(confirm, bool):
            raise TypeError("confirm must be True or False")

        payment = Payment(booking, method)            # raises if not PENDING_PAYMENT or a bad method
        if confirm:
            booking.confirm_payment()
            payment.status = Payment.SUCCESS
            booking.payment = payment                 # so the e-ticket finds it without searching payments
        else:
            booking.fail_payment()                    # changes the status first, then releases the seats
            payment.status = Payment.FAILED
        self.payments[payment.payment_id] = payment
        return payment                                # a failed payment is a result, not an error

    def cancel_ticket(self, ticket_id):
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            raise ValueError(f"Ticket {ticket_id} not found")
        # The payment charges for every ticket in the booking, so none may be dropped before it's paid.
        if ticket.booking is not None and ticket.booking.status == Booking.PENDING_PAYMENT:
            raise ValueError(f"Ticket {ticket_id} can't be cancelled until booking "
                             f"{ticket.booking.booking_id} is paid")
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
check("every status has an entry in the table", set(Booking.ALLOWED_MOVES), {"PENDING_PAYMENT", "CONFIRMED", "PAYMENT_FAILED"})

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
