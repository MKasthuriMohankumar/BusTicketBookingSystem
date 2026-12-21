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
        Passenger.check_phone(self.phone_number)
        if self.gender not in Passenger.VALID_GENDERS:
            raise ValueError(f"Gender must be one of: {', '.join(Passenger.VALID_GENDERS)}")

    @staticmethod
    def check_phone(phone):
        # isascii as well, because isdigit alone accepts characters such as "²".
        if len(phone) != 10 or not (phone.isascii() and phone.isdigit()):
            raise ValueError("Phone number must be exactly 10 digits")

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
    TIME_FORMAT = "%H:%M"                   # e.g. "21:00"

    def __init__(self, bus_number, source, destination, departure_date, departure_time, fare, rows, seats_per_row):
        self.bus_number = bus_number.strip().upper()   # stored as "TN01"; get_bus does the same
        self.source = source.strip()
        self.destination = destination.strip()
        # One datetime holds both parts, so buses can be compared and sorted by it.
        self.departure = datetime.combine(Bus.parse_date(departure_date), Bus.parse_time(departure_time))
        self.fare = fare
        self.rows = rows
        self.seats_per_row = seats_per_row
        self._validate()

        # 2D grid: seats[row][col]. The comprehension builds a separate list for each
        # row; [[...] * n] * rows would make every row the same list object.
        self.seats = [[Bus.AVAILABLE] * self.seats_per_row for _ in range(self.rows)]
        self.available_seats = self.total_seats
        self.waiting_list = Queue()          # Passengers; only has people in it while the bus is full

    @property
    def total_seats(self):
        return self.rows * self.seats_per_row

    @staticmethod
    def parse_date(text):
        # strptime rejects impossible dates such as "31-02-2026", but its message is written for programmers.
        try:
            return datetime.strptime(text.strip(), Bus.DATE_FORMAT).date()
        except ValueError:
            raise ValueError("Date must be a real date as DD-MM-YYYY, e.g. 25-12-2026") from None

    @staticmethod
    def parse_time(text):
        try:
            return datetime.strptime(text.strip(), Bus.TIME_FORMAT).time()
        except ValueError:
            raise ValueError("Time must be a real 24-hour time as HH:MM, e.g. 21:30") from None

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
        return seat                                   # normalised, for the caller to put on the Ticket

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
        self.refund = 0              # set when it is cancelled

    def cancel(self, refund_percent=0):
        if self.status == Ticket.CANCELLED:
            raise ValueError(f"Ticket {self.ticket_id} is already cancelled")
        self.status = Ticket.CANCELLED
        refund = round(self.fare * refund_percent / 100, 2)
        self.refund = int(refund) if refund == int(refund) else refund   # 650, not 650.0

    def __str__(self):
        return (f"{self.ticket_id} | {self.passenger.name} | "
                f"{self.bus.bus_number} {self.bus.source} → {self.bus.destination} | "
                f"Seat {self.seat_label} | ₹{self.fare} | {self.status}")


class Booking:
    # One purchase: a group of tickets on the same bus, one ticket per seat and passenger.
    PENDING_PAYMENT = "PENDING_PAYMENT"      # seats are held while the customer pays
    CONFIRMED = "CONFIRMED"
    PAYMENT_FAILED = "PAYMENT_FAILED"        # seats have been released
    CANCELLED = "CANCELLED"                  # was paid, then every ticket was cancelled

    # State machine: status -> the statuses it may move to. An empty set means a final state.
    # set(), not {}: {} is an empty dict.
    ALLOWED_MOVES = {
        PENDING_PAYMENT: {CONFIRMED, PAYMENT_FAILED},
        CONFIRMED: {CANCELLED},
        PAYMENT_FAILED: set(),
        CANCELLED: set(),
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

    def cancel(self, refund_percent):
        # Returns the refund for the tickets cancelled now. _move_to comes first, as in fail_payment.
        self._move_to(Booking.CANCELLED)
        refund = 0
        for ticket in self.tickets:
            if ticket.status == Ticket.CONFIRMED:    # one cancelled earlier has already had its refund
                ticket.cancel(refund_percent)
                self.bus.free_seat(ticket.seat_label)
                refund += ticket.refund
        return refund

    def confirmed_seats(self):
        return [ticket.seat_label for ticket in self.tickets if ticket.status == Ticket.CONFIRMED]

    @property
    def refund_amount(self):
        # Everything refunded so far. Added up from the tickets, so the two can't disagree.
        return sum(ticket.refund for ticket in self.tickets)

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


class Node:
    # One link in the chain: a value, and a pointer to the node behind it.
    def __init__(self, value):
        self.value = value
        self.next = None             # None means this is the last node


class Queue:
    # First in, first out, on a singly linked list: join at the tail, leave from the head.
    # Always true: head and tail are both None (empty), or both are nodes and tail.next is None.

    def __init__(self):
        self._head = None            # front: the next to leave
        self._tail = None            # back: the last to join
        self._size = 0

    def enqueue(self, value):
        node = Node(value)
        if self.is_empty():
            self._head = node        # the only node is both the front and the back
        else:
            self._tail.next = node   # link it behind the old tail, before tail moves
        self._tail = node
        self._size += 1

    def dequeue(self):
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty queue")
        value = self._head.value
        self._head = self._head.next     # no items shift: only this pointer moves, O(1)
        if self._head is None:
            self._tail = None        # that was the last item, so tail must not keep the removed node
        self._size -= 1
        return value

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty queue")
        return self._head.value

    def is_empty(self):
        return self._head is None

    def __len__(self):
        return self._size            # O(1): stored, because counting would walk every node

    def __iter__(self):
        # yield hands over one value and pauses here until the next is asked for.
        node = self._head
        while node is not None:
            yield node.value
            node = node.next

    def remove(self, value):
        # Removes the first match, O(n). A node has no pointer backwards, so keep the previous one as we walk.
        previous, node = None, self._head
        while node is not None and node.value != value:
            previous, node = node, node.next
        if node is None:
            raise ValueError(f"{value} is not in the queue")

        if previous is None:
            self._head = node.next       # removing the head
        else:
            previous.next = node.next    # skip over the node
        if node is self._tail:
            self._tail = previous        # removing the tail; previous is None if it was the only item
        self._size -= 1


class MinHeap:
    # Always gives the item with the smallest key. A complete binary tree stored in a plain list:
    # the parent of i is (i - 1) // 2, and its children are 2i + 1 and 2i + 2.
    # Always true: no child is smaller than its parent, so the smallest item is at index 0.

    def __init__(self, key):
        self._items = []
        self._key = key              # takes an item and returns the value to compare, as in merge_sort

    def push(self, item):
        self._items.append(item)     # the next free place in the tree, which may break the rule
        self._sift_up(len(self._items) - 1)

    def pop(self):
        if self.is_empty():
            raise IndexError("Cannot pop from an empty heap")
        smallest = self._items[0]
        last = self._items.pop()     # take from the end, so nothing shifts
        if self._items:              # if that was the only item, there is nothing to put back
            self._items[0] = last
            self._sift_down(0)
        return smallest

    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty heap")
        return self._items[0]

    def is_empty(self):
        return len(self._items) == 0

    def __len__(self):
        return len(self._items)

    def _less(self, i, j):
        return self._key(self._items[i]) < self._key(self._items[j])

    def _swap(self, i, j):
        self._items[i], self._items[j] = self._items[j], self._items[i]

    def _sift_up(self, i):
        # Each swap climbs one level, and a tree of n items has about log2(n) levels: O(log n).
        while i > 0:
            parent = (i - 1) // 2
            if not self._less(i, parent):    # equal keys stay put: the rule already holds
                return
            self._swap(i, parent)
            i = parent

    def _sift_down(self, i):
        while True:
            smallest = i
            for child in (2 * i + 1, 2 * i + 2):
                if child < len(self._items) and self._less(child, smallest):   # it may have 0, 1 or 2 children
                    smallest = child
            if smallest == i:
                return
            # The smaller child must be the one to move up: it becomes the other child's parent.
            self._swap(i, smallest)
            i = smallest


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
    # (at least this many hours before departure, refund percent). Checked in order, so longest first.
    REFUND_RULES = [(24, 100), (6, 50), (0, 0)]

    def __init__(self):
        self.buses = []              # keeps the order buses were added, for displaying
        self.buses_by_number = {}    # bus_number -> Bus, for O(1) lookup
        self.tickets = {}            # ticket_id -> Ticket
        self.bookings = {}           # booking_id -> Booking
        self.bookings_by_phone = {}  # contact phone -> [Booking, ...], oldest first
        self.payments = {}           # payment_id -> Payment, failed ones included
        self.trip_index = {}         # (source, destination, date) -> [Bus, ...]

    @staticmethod
    def _city_key(city):
        # The one place that normalises city names, so the trip index and the route graph always agree.
        return city.strip().lower()

    @classmethod
    def _trip_key(cls, source, destination, date):
        # The one place that builds keys, so adding and looking up always normalise the same way.
        # A tuple is hashable, so it can be a dict key; a list can't.
        return cls._city_key(source), cls._city_key(destination), date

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

    @staticmethod
    def _find(records, record_id, kind):
        # Shared by get_booking and get_ticket: " bkg5001" finds "BKG5001".
        if not isinstance(record_id, str):
            raise TypeError(f"{kind} ID must be text")
        record_id = record_id.strip().upper()
        if record_id not in records:
            raise ValueError(f"{kind} {record_id} not found")
        return records[record_id]

    def get_booking(self, booking_id):
        return self._find(self.bookings, booking_id, "Booking")

    def get_ticket(self, ticket_id):
        return self._find(self.tickets, ticket_id, "Ticket")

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
        if not all(isinstance(value, str) for value in (source, destination, date, sort_by)):
            raise TypeError("Source, destination, date and sort_by must be text")
        sort_by = sort_by.strip().lower()
        # Checked before the lookup, so a bad sort_by is an error even when no trips match.
        if sort_by not in self.SORT_KEYS:
            raise ValueError(f"sort_by must be one of: {', '.join(self.SORT_KEYS)}")
        travel_date = Bus.parse_date(date)            # ValueError if invalid

        # get, not setdefault: a search must not add empty keys to the index.
        trips = self.trip_index.get(self._trip_key(source, destination, travel_date), [])
        # Buses that have left can't be booked, so don't offer them. This also makes the copy that
        # merge_sort needs, for the same reason as in sort_by_fare: a list of one comes back as it is.
        trips = [bus for bus in trips if not bus.has_departed()]
        return merge_sort(trips, key=self.SORT_KEYS[sort_by])

    def build_route_graph(self):
        # Adjacency list: city -> [(next city, Bus), ...]. Each bus is one directed edge, so two buses on the
        # same route are two edges. O(n). Rebuilt for each search, not stored: buses depart as time passes,
        # with no method call that could update a stored graph.
        # A city that no bus leaves from has no key, so look cities up with graph.get(city, []).
        graph = {}
        for bus in self.buses:
            if not bus.has_departed():
                edge = (self._city_key(bus.destination), bus)
                graph.setdefault(self._city_key(bus.source), []).append(edge)
        return graph

    def _route_ends(self, source, destination):
        # Shared checks for the two route searches. Returns both cities as graph keys.
        if not isinstance(source, str) or not isinstance(destination, str):
            raise TypeError("Source and destination must be text")
        source, destination = self._city_key(source), self._city_key(destination)
        if source == destination:
            raise ValueError("Source and destination cannot be the same")
        return source, destination

    @staticmethod
    def _rebuild_path(came_from, source, destination):
        # Walk backwards from the destination, one bus at a time, then reverse into travel order.
        buses = []
        city = destination
        while city != source:
            city, bus = came_from[city]
            buses.append(bus)
        return buses[::-1]

    # Both route searches look only at which cities are linked. They don't check that one bus arrives
    # before the next one leaves: a Bus has no arrival time.

    def fewest_changes(self, source, destination):
        # BFS, O(V + E): the route with the fewest buses, as a list of buses. [] if there is no route.
        source, destination = self._route_ends(source, destination)
        graph = self.build_route_graph()
        to_explore = Queue()
        to_explore.enqueue(source)
        visited = {source}           # without it, Chennai <-> Madurai would refill the queue forever
        came_from = {}               # city -> (previous city, bus that got us here)

        while not to_explore.is_empty():
            city = to_explore.dequeue()
            for next_city, bus in graph.get(city, []):
                if next_city in visited:
                    continue
                # Marked when added, not when taken out, so a city can't be queued twice.
                visited.add(next_city)
                came_from[next_city] = (city, bus)
                if next_city == destination:     # cities are reached level by level, so this is the shortest
                    return self._rebuild_path(came_from, source, destination)
                to_explore.enqueue(next_city)
        return []

    def cheapest_route(self, source, destination):
        # Dijkstra: the route with the lowest total fare, as (list of buses, total fare). ([], 0) if there is no route.
        # Relies on fares never being negative, which Bus checks.
        source, destination = self._route_ends(source, destination)
        graph = self.build_route_graph()
        best = {source: 0}           # city -> cheapest fare known so far
        came_from = {}               # city -> (previous city, bus that got us here)
        to_explore = MinHeap(key=lambda entry: entry[0])     # (total fare so far, city)
        to_explore.push((0, source))

        while not to_explore.is_empty():
            total, city = to_explore.pop()
            if total > best[city]:
                continue             # stale: a cheaper way here was found after this entry was pushed
            if city == destination:  # checked on pop, not on push: only now is its fare final
                return self._rebuild_path(came_from, source, destination), total
            for next_city, bus in graph.get(city, []):
                new_total = total + bus.fare
                if next_city not in best or new_total < best[next_city]:
                    best[next_city] = new_total
                    came_from[next_city] = (city, bus)
                    to_explore.push((new_total, next_city))
        return [], 0

    def sort_by_fare(self):
        # Merge sort, O(n log n). Sort a copy: merge_sort returns a list of 0 or 1 items
        # as it is, which would hand the caller self.buses itself.
        return merge_sort(self.buses[:], key=lambda bus: bus.fare)

    def cheapest_buses(self, k):
        # The k cheapest buses, cheapest first, ties by departure. O(n log k), against O(n log n) to sort them all.
        # Departed buses are left out, as in search_trips: customers see this list.
        if not isinstance(k, int) or isinstance(k, bool):
            raise TypeError("k must be a whole number")
        if k < 1:
            raise ValueError("k must be at least 1")
        key = self.SORT_KEYS["fare"]

        # Holds the best k so far with the WORST of them on top, ready to be replaced. Reversing the key turns
        # the min-heap into a max-heap. A datetime can't be negated, but datetime.min - departure can be
        # compared, and it is smaller for a later bus.
        best = MinHeap(key=lambda bus: (-bus.fare, datetime.min - bus.departure))
        for bus in self.buses:
            if bus.has_departed():
                continue
            if len(best) < k:
                best.push(bus)
            elif key(bus) < key(best.peek()):
                best.pop()
                best.push(bus)

        result = []
        while not best.is_empty():
            result.append(best.pop())        # worst first
        return result[::-1]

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
        # The contact phone is the first passenger's, as on the e-ticket. Passenger has already stripped it.
        self.bookings_by_phone.setdefault(passengers[0].phone_number, []).append(booking)
        return booking

    def my_bookings(self, phone):
        # Every booking made with this contact phone, newest first, whatever its status.
        if not isinstance(phone, str):
            raise TypeError("Phone number must be text")
        # get, not setdefault: a search must not add empty keys. [::-1] makes a new, reversed list,
        # so the caller can't change the index.
        return self.bookings_by_phone.get(phone.strip(), [])[::-1]

    def pay(self, booking_id, method, confirm):
        # Simulated payment: confirm=True means it went through, False means it failed or was cancelled.
        booking = self.get_booking(booking_id)        # one lookup, O(1)
        # Must be a real bool: text such as "no" counts as true in an if, so it would confirm the payment.
        if not isinstance(confirm, bool):
            raise TypeError("confirm must be True or False")

        payment = Payment(booking, method)            # raises if not PENDING_PAYMENT or a bad method
        freed = [] if confirm else booking.confirmed_seats()   # read now: fail_payment cancels the tickets
        if confirm:
            booking.confirm_payment()
            payment.status = Payment.SUCCESS
            booking.payment = payment                 # so the e-ticket finds it without searching payments
        else:
            booking.fail_payment()                    # changes the status first, then releases the seats
            payment.status = Payment.FAILED
        self.payments[payment.payment_id] = payment
        self._offer_seats(booking.bus, freed)
        return payment                                # a failed payment is a result, not an error

    def _offer_seats(self, bus, seats):
        # Gives each freed seat to the next person waiting, as a new booking they still have to pay for.
        for seat in seats:
            if bus.waiting_list.is_empty() or bus.has_departed():
                return
            selection = SeatSelection(bus)
            selection.pick(seat)
            self.book_selection(selection, [bus.waiting_list.peek()])
            bus.waiting_list.dequeue()                # only after booking worked, so an error can't lose them

    def join_waiting_list(self, bus_number, passenger):
        # Returns the passenger's position in the queue, counting from 1.
        bus = self.get_bus(bus_number)
        if not isinstance(passenger, Passenger):
            raise TypeError("passenger must be a Passenger")
        self._check_not_departed(bus)
        if bus.available_seats > 0:
            raise ValueError(f"Bus {bus.bus_number} still has {bus.available_seats} seat(s) available")
        if any(waiting.phone_number == passenger.phone_number for waiting in bus.waiting_list):   # O(n)
            raise ValueError(f"This phone number is already on the waiting list for bus {bus.bus_number}")
        bus.waiting_list.enqueue(passenger)
        return len(bus.waiting_list)

    def leave_waiting_list(self, bus_number, phone):
        # Returns the Passenger who left.
        bus = self.get_bus(bus_number)
        if not isinstance(phone, str):
            raise TypeError("Phone number must be text")
        for passenger in bus.waiting_list:
            if passenger.phone_number == phone.strip():
                bus.waiting_list.remove(passenger)    # safe while looping only because we return at once
                return passenger
        raise ValueError(f"This phone number is not on the waiting list for bus {bus.bus_number}")

    @staticmethod
    def refund_percent(time_left):
        # Takes the time left rather than a bus, so tests can try any value without waiting.
        hours_left = time_left.total_seconds() / 3600
        for hours, percent in BusTicketBooking.REFUND_RULES:
            if hours_left >= hours:
                return percent
        raise ValueError("No refund: the bus has already departed")

    def current_refund_percent(self, bus):
        self._check_not_departed(bus)
        return self.refund_percent(bus.departure - datetime.now())

    def cancel_booking(self, booking_id):
        # Cancels every ticket still confirmed and returns the refund for them.
        booking = self.get_booking(booking_id)
        percent = self.current_refund_percent(booking.bus)   # raises if departed, before anything changes
        freed = booking.confirmed_seats()                 # read now: cancel() leaves none confirmed
        refund = booking.cancel(percent)                  # raises unless the booking is CONFIRMED
        self._offer_seats(booking.bus, freed)
        return refund

    def cancel_ticket(self, ticket_id):
        # Returns the ticket; ticket.refund holds what it earned.
        ticket = self.get_ticket(ticket_id)
        booking = ticket.booking
        # The payment charges for every ticket in the booking, so none may be dropped before it's paid.
        if booking is not None and booking.status == Booking.PENDING_PAYMENT:
            raise ValueError(f"Ticket {ticket.ticket_id} can't be cancelled until booking {booking.booking_id} is paid")
        percent = self.current_refund_percent(ticket.bus)
        if booking is None:
            percent = 0              # from book_ticket: no payment was taken, so there is nothing to refund

        # cancel() must come first: it rejects a ticket that is already cancelled, whose
        # seat may now belong to someone else. Freeing first would take their seat away.
        ticket.cancel(percent)
        ticket.bus.free_seat(ticket.seat_label)
        # That was the last confirmed ticket, so nothing is left of the booking.
        if booking is not None and all(t.status == Ticket.CANCELLED for t in booking.tickets):
            booking._move_to(Booking.CANCELLED)
        self._offer_seats(ticket.bus, [ticket.seat_label])
        return ticket
