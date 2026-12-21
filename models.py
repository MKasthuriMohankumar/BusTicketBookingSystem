"""The things the system works with: passengers, buses, seat picks, tickets, bookings and payments."""
from datetime import datetime

from data_structures import Queue, Stack


def require(value, kind, message):
    # Shared type check. bool is a kind of int in Python, so True must not pass as a number.
    if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
        raise TypeError(message)


class Passenger:
    VALID_GENDERS = ("Male", "Female", "Other")

    def __init__(self, name, age, gender, phone_number):
        self.name = name.strip()
        self.age = age
        self.gender = gender.strip().capitalize()
        self.phone_number = phone_number.strip()

        if not self.name:
            raise ValueError("Name must be entered")
        require(age, int, "Age must be a whole number")
        if not 0 < age <= 120:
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
    # [(name, age, gender, phone), ...] -> [Passenger, ...]. All of them, or an error saying which one is wrong.
    passengers = []
    for position, detail in enumerate(details, start=1):
        try:
            name, age, gender, phone_number = detail
            passengers.append(Passenger(name, age, gender, phone_number))
        except (ValueError, TypeError, AttributeError) as e:   # AttributeError: None has no strip()
            raise ValueError(f"Passenger {position}: {e}") from e
    return passengers


class Bus:
    AVAILABLE = "AVAILABLE"
    BOOKED = "BOOKED"
    MAX_SEATS_PER_ROW = 26
    DATE_FORMAT = "%d-%m-%Y"
    TIME_FORMAT = "%H:%M"

    def __init__(self, bus_number, source, destination, departure_date, departure_time, fare, rows, seats_per_row):
        self.bus_number = bus_number.strip().upper()
        self.source = source.strip()
        self.destination = destination.strip()
        self.departure = datetime.combine(Bus.parse_date(departure_date), Bus.parse_time(departure_time))
        self.fare = fare
        self.rows = rows
        self.seats_per_row = seats_per_row
        self._validate()

        # A separate list per row; [[...] * n] * rows would make every row the same list object.
        self.seats = [[Bus.AVAILABLE] * seats_per_row for _ in range(rows)]
        self.available_seats = self.total_seats
        self.waiting_list = Queue()          # Passengers, first come, first served

    def _validate(self):
        if not self.bus_number:
            raise ValueError("Bus number must be entered")
        if not self.source or not self.destination:
            raise ValueError("Source and destination must be entered")
        if self.source.lower() == self.destination.lower():
            raise ValueError("Source and destination cannot be the same")
        require(self.fare, (int, float), "Fare must be a number")
        if self.fare < 0:
            raise ValueError("Fare must be a non-negative number")
        for value in (self.rows, self.seats_per_row):
            require(value, int, "Rows and seats per row must be whole numbers")
        if self.rows <= 0 or self.seats_per_row <= 0:
            raise ValueError("Rows and seats per row must be positive integers")
        if self.seats_per_row > Bus.MAX_SEATS_PER_ROW:
            raise ValueError(f"Seats per row cannot exceed {Bus.MAX_SEATS_PER_ROW} (A-Z)")

    @property
    def total_seats(self):
        return self.rows * self.seats_per_row

    @staticmethod
    def parse_date(text):
        try:
            return datetime.strptime(text.strip(), Bus.DATE_FORMAT).date()
        except ValueError:           # strptime's own message is written for programmers
            raise ValueError("Date must be a real date as DD-MM-YYYY, e.g. 25-12-2026") from None

    @staticmethod
    def parse_time(text):
        try:
            return datetime.strptime(text.strip(), Bus.TIME_FORMAT).time()
        except ValueError:
            raise ValueError("Time must be a real 24-hour time as HH:MM, e.g. 21:30") from None

    def has_departed(self):
        return self.departure <= datetime.now()

    def label_to_index(self, label):
        # "3D" -> (2, 3). Everything before the last character is the row, so "10A" works.
        require(label, str, "Seat label must be text, e.g. '3D'")
        label = label.strip().upper()
        if len(label) < 2 or not label[:-1].isdecimal() or not "A" <= label[-1] <= "Z":
            raise ValueError(f"Invalid seat label {label!r}: expected a row number then a letter, e.g. 3D")
        row = int(label[:-1]) - 1
        col = ord(label[-1]) - ord("A")
        if not 0 <= row < self.rows or not 0 <= col < self.seats_per_row:
            raise ValueError(f"Seat {label} does not exist on bus {self.bus_number}")
        return row, col

    def index_to_label(self, row, col):
        if not 0 <= row < self.rows or not 0 <= col < self.seats_per_row:
            raise IndexError(f"No seat at row {row}, column {col}")
        return f"{row + 1}{chr(ord('A') + col)}"

    def clean_label(self, label):
        # " 3b " -> "3B". Raises if the seat doesn't exist.
        return self.index_to_label(*self.label_to_index(label))

    def is_available(self, label):
        row, col = self.label_to_index(label)
        return self.seats[row][col] == Bus.AVAILABLE

    def book_seat(self, label):
        # Check first, then change, so a failed booking leaves the grid and counter untouched.
        seat = self.clean_label(label)
        if not self.is_available(seat):
            raise ValueError(f"Seat {seat} is already booked")
        self._set_seat(seat, Bus.BOOKED, -1)
        return seat

    def free_seat(self, label):
        seat = self.clean_label(label)
        if self.is_available(seat):
            raise ValueError(f"Seat {seat} is not booked")
        self._set_seat(seat, Bus.AVAILABLE, +1)
        return seat

    def _set_seat(self, seat, status, change):
        row, col = self.label_to_index(seat)
        self.seats[row][col] = status
        self.available_seats += change

    def display_seats(self):
        letters = [chr(ord("A") + i) for i in range(self.seats_per_row)]
        width = max(2, len(str(self.rows)))      # row labels share one width, so rows 9 and 10 line up
        print(" " * (width + 3) + "   ".join(letters))
        for row_number, row in enumerate(self.seats, start=1):
            cells = ["[X]" if seat == Bus.BOOKED else "[ ]" for seat in row]
            print(f"{row_number:>{width}}  " + " ".join(cells))

    def __str__(self):
        return (f"Bus {self.bus_number} | {self.source} -> {self.destination} | "
                f"Departs: {self.departure.strftime('%d %b %Y, %H:%M')} | Fare: {self.fare} | "
                f"Available: {self.available_seats}/{self.total_seats}")


class SeatSelection:
    """One customer choosing seats on one bus. Nothing is booked here."""

    def __init__(self, bus):
        require(bus, Bus, "bus must be a Bus")
        self.bus = bus
        self._picks = Stack()        # remembers the order, so undo knows the latest pick
        self._picked = set()         # the same seats, for an O(1) "already picked?" check

    def pick(self, label):
        seat = self.bus.clean_label(label)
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
        seat = self._picks.pop()
        self._picked.remove(seat)
        return seat

    def seats(self):
        return self._picks.to_list()

    def __len__(self):
        return len(self._picks)


class Ticket:
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    counter = 1000

    def __init__(self, passenger, bus, seat_label):
        # Validate first, so a rejected ticket doesn't use up an ID.
        require(passenger, Passenger, "passenger must be a Passenger")
        require(bus, Bus, "bus must be a Bus")
        self.seat_label = bus.clean_label(seat_label)
        self.passenger = passenger
        self.bus = bus
        self.fare = bus.fare         # the price paid, so later fare changes don't affect it
        Ticket.counter += 1          # not self.counter: that would create a separate counter on each ticket
        self.ticket_id = f"TKT{Ticket.counter}"
        self.booking_time = datetime.now()
        self.status = Ticket.CONFIRMED
        self.booking = None          # set by Booking; stays None for a ticket from book_ticket
        self.refund = 0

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
    """One purchase: tickets on the same bus, one per seat and passenger."""
    PENDING_PAYMENT = "PENDING_PAYMENT"      # seats are held while the customer pays
    CONFIRMED = "CONFIRMED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    CANCELLED = "CANCELLED"

    # State machine: status -> the statuses it may move to. An empty set means a final state.
    ALLOWED_MOVES = {
        PENDING_PAYMENT: {CONFIRMED, PAYMENT_FAILED},
        CONFIRMED: {CANCELLED},
        PAYMENT_FAILED: set(),
        CANCELLED: set(),
    }
    counter = 5000

    def __init__(self, tickets):
        tickets = tuple(tickets)     # own copy: later changes to the caller's list can't affect it
        if not tickets:
            raise ValueError("A booking needs at least one ticket")
        seats = set()
        for ticket in tickets:
            require(ticket, Ticket, "tickets must contain only Ticket objects")
            if ticket.status != Ticket.CONFIRMED:
                raise ValueError(f"Ticket {ticket.ticket_id} is not confirmed")
            if ticket.bus is not tickets[0].bus:
                raise ValueError("All tickets in a booking must be for the same bus")
            if ticket.seat_label in seats:
                raise ValueError(f"Seat {ticket.seat_label} appears more than once")
            seats.add(ticket.seat_label)

        self.tickets = tickets
        self.bus = tickets[0].bus
        Booking.counter += 1
        self.booking_id = f"BKG{Booking.counter}"
        self.status = Booking.PENDING_PAYMENT    # after this, only _move_to sets it
        self.payment = None          # the successful Payment, set by BusTicketBooking.pay
        for ticket in tickets:
            ticket.booking = self

    def _move_to(self, new_status):
        # Every status change goes through here, so an illegal move can't slip past. O(1).
        if new_status not in Booking.ALLOWED_MOVES[self.status]:
            raise ValueError(f"Booking {self.booking_id} cannot move from {self.status} to {new_status}")
        self.status = new_status

    def confirm_payment(self):
        self._move_to(Booking.CONFIRMED)

    def fail_payment(self):
        self._move_to(Booking.PAYMENT_FAILED)    # first: rejects a bad move before any seat is touched
        self._release_tickets(0)

    def cancel(self, refund_percent):
        self._move_to(Booking.CANCELLED)
        return self._release_tickets(refund_percent)

    def _release_tickets(self, refund_percent):
        # Returns the refund. Skips tickets cancelled earlier: their seats may belong to someone else now.
        refund = 0
        for ticket in self.tickets:
            if ticket.status == Ticket.CONFIRMED:
                ticket.cancel(refund_percent)
                self.bus.free_seat(ticket.seat_label)
                refund += ticket.refund
        return refund

    def confirmed_seats(self):
        return [ticket.seat_label for ticket in self.tickets if ticket.status == Ticket.CONFIRMED]

    @property
    def refund_amount(self):
        return sum(ticket.refund for ticket in self.tickets)

    @property
    def total_fare(self):
        # The price of the purchase, so cancelled tickets still count.
        return sum(ticket.fare for ticket in self.tickets)

    def __len__(self):
        return len(self.tickets)

    def __str__(self):
        lines = [f"{self.booking_id} | {len(self)} ticket(s) | Total: ₹{self.total_fare} | {self.status}"]
        return "\n".join(lines + [f"  {ticket}" for ticket in self.tickets])


class Payment:
    """Simulated only: method is just a label. Never store card numbers, UPI IDs or PINs here."""
    VALID_METHODS = ("UPI", "Card", "Net Banking")
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    counter = 7000

    def __init__(self, booking, method):
        require(booking, Booking, "booking must be a Booking")
        if booking.status != Booking.PENDING_PAYMENT:
            raise ValueError(f"Booking {booking.booking_id} is not waiting for payment ({booking.status})")
        self.method = self._clean_method(method)
        self.booking = booking
        self.amount = booking.total_fare     # not a parameter: the caller must not choose the price
        Payment.counter += 1
        self.payment_id = f"PAY{Payment.counter}"
        self.payment_time = datetime.now()
        self.status = Payment.PENDING

    @staticmethod
    def _clean_method(method):
        require(method, str, "Payment method must be text, e.g. 'UPI'")
        for valid in Payment.VALID_METHODS:
            if method.strip().lower() == valid.lower():
                return valid
        # Don't repeat the input: someone might have typed a card number.
        raise ValueError(f"Payment method must be one of: {', '.join(Payment.VALID_METHODS)}")

    def __str__(self):
        return (f"{self.payment_id} | {self.booking.booking_id} | ₹{self.amount} | {self.method} | "
                f"{self.payment_time.strftime('%d %b %Y, %H:%M')} | {self.status}")


def format_e_ticket(booking):
    require(booking, Booking, "booking must be a Booking")
    if booking.status != Booking.CONFIRMED:
        raise ValueError(f"Booking {booking.booking_id} has no e-ticket: its status is {booking.status}")
    if booking.payment is None:
        raise ValueError(f"Booking {booking.booking_id} has no payment recorded")

    bus, payment, tickets = booking.bus, booking.payment, booking.tickets
    name_width = max(len("Name"), *(len(ticket.passenger.name) for ticket in tickets))

    def table_row(ticket_id, seat, name, age, gender, fare, status):
        # One place sets the widths, so the header and the rows can't get out of line.
        return f"{ticket_id:<9} {seat:<5} {name:<{name_width}} {age:>4}  {gender:<7} {fare:>8}  {status}"

    header = table_row("Ticket", "Seat", "Name", "Age", "Gender", "Fare", "Status")
    rows = [table_row(ticket.ticket_id, ticket.seat_label, ticket.passenger.name, ticket.passenger.age,
                      ticket.passenger.gender, f"₹{ticket.fare}", ticket.status) for ticket in tickets]
    width = len(header) - len("Status") + len("CANCELLED")      # the longest status
    details = [
        ("Booking ID", booking.booking_id),
        ("Payment", f"{payment.payment_id} ({payment.method})"),
        ("Bus", bus.bus_number),
        ("Route", f"{bus.source} → {bus.destination}"),
        ("Departure", bus.departure.strftime("%d %b %Y, %H:%M")),
        ("Contact phone", tickets[0].passenger.phone_number),
        ("Booked on", tickets[0].booking_time.strftime("%d %b %Y, %H:%M")),
    ]
    double, line = "=" * width, "-" * width
    return "\n".join([double, f"{'E-TICKET':^{width}}".rstrip(), double,
                      *(f"{label:<14}: {value}" for label, value in details),
                      line, header, line, *rows, line,
                      f"{'Total paid':<14}: ₹{payment.amount}", double])
