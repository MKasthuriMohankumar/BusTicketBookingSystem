# The things the system works with: Passenger, Bus, Ticket, Booking and Payment.

from datetime import datetime
from data_structures import Queue

DATE_FORMAT = "%d-%m-%Y"                         # e.g. 25-12-2026
PAYMENT_METHODS = ["UPI", "Card", "Net Banking"]
GST_RATES = {"AC": 5, "Non-AC": 0}               # GST in percent for each bus type
# Simplification: every trip is split as CGST + SGST; real interstate trips use IGST 5% instead.


def parse_date(text):
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError:
        raise ValueError("Date must be a real date as DD-MM-YYYY, e.g. 25-12-2026")


class Passenger:
    def __init__(self, name, age, gender, phone, needs_priority):
        name = name.strip()
        gender = gender.strip().capitalize()
        phone = phone.strip()
        if name == "":
            raise ValueError("Name must be entered")
        if age < 1 or age > 120:
            raise ValueError("Age must be between 1 and 120")
        if gender not in ["Male", "Female", "Other"]:
            raise ValueError("Gender must be Male, Female or Other")
        if len(phone) != 10 or not phone.isdecimal():
            raise ValueError("Phone number must be exactly 10 digits")
        self.name = name
        self.age = age
        self.gender = gender
        self.phone = phone
        # Only yes/no is kept, never the reason (pregnant, elderly or differently abled), as that is private.
        self.priority = age >= 60 or needs_priority

    def __str__(self):
        return f"{self.name} | Age: {self.age} | {self.gender} | Phone: {self.phone}"


class Bus:
    def __init__(self, number, source, destination, date, time, fare, rows, seats_per_row, bus_type):
        number = number.strip().upper()
        source = source.strip()
        destination = destination.strip()
        if number == "":
            raise ValueError("Bus number must be entered")
        if source == "" or destination == "":
            raise ValueError("Source and destination must be entered")
        if source.lower() == destination.lower():
            raise ValueError("Source and destination cannot be the same")
        if fare < 0:
            raise ValueError("Fare cannot be negative")
        if rows < 1 or seats_per_row < 1:
            raise ValueError("Rows and seats per row must be at least 1")
        if seats_per_row > 26:
            raise ValueError("Seats per row cannot be more than 26 (A to Z)")
        bus_type = bus_type.strip().lower()
        if bus_type == "ac":
            bus_type = "AC"
        elif bus_type == "non-ac":
            bus_type = "Non-AC"
        else:
            raise ValueError("Bus type must be AC or Non-AC")
        try:
            self.departure = datetime.strptime(date.strip() + " " + time.strip(), DATE_FORMAT + " %H:%M")
        except ValueError:
            raise ValueError("Date must be DD-MM-YYYY and time must be HH:MM, e.g. 25-12-2026 21:30")

        self.number = number
        self.source = source
        self.destination = destination
        self.fare = fare
        self.rows = rows
        self.seats_per_row = seats_per_row
        self.bus_type = bus_type

        # 2D list: seats[row][column]. None = free, or "M" / "F" / "O" = the passenger's gender.
        # The loop makes a new list for each row. [[None] * n] * rows would share one row.
        self.seats = []
        for row in range(rows):
            self.seats.append([None] * seats_per_row)
        self.free_seats = rows * seats_per_row
        self.waiting_list = Queue()          # people waiting while the bus is full

    def has_departed(self):
        return self.departure <= datetime.now()

    def seat_to_index(self, label):
        """'3B' -> (2, 1). The row number is everything before the last character."""
        label = label.strip().upper()
        if len(label) < 2 or not label[:-1].isdecimal() or not label[-1].isalpha():
            raise ValueError("A seat looks like 3B: a row number, then a letter")
        row = int(label[:-1]) - 1                 # people count from 1, lists from 0
        col = ord(label[-1]) - ord("A")           # 'A' -> 0, 'B' -> 1, ...
        if row < 0 or row >= self.rows or col < 0 or col >= self.seats_per_row:
            raise ValueError("Seat " + label + " does not exist on bus " + self.number)
        return row, col

    def index_to_seat(self, row, col):
        """(2, 1) -> '3B'"""
        return str(row + 1) + chr(ord("A") + col)

    def is_free(self, label):
        row, col = self.seat_to_index(label)
        return self.seats[row][col] is None

    def book_seat(self, label, gender):
        row, col = self.seat_to_index(label)
        seat = self.index_to_seat(row, col)       # tidy label, e.g. " 3b " -> "3B"
        if self.seats[row][col] is not None:
            raise ValueError("Seat " + seat + " is already booked")
        self.seats[row][col] = gender.strip()[0].upper()   # "Male" -> "M", "Female" -> "F", "Other" -> "O"
        self.free_seats -= 1
        return seat

    def free_seat(self, label):
        row, col = self.seat_to_index(label)
        if self.seats[row][col] is not None:
            self.seats[row][col] = None
            self.free_seats += 1

    # ---------- Priority seats (row 1) ----------

    def has_priority_row(self):
        return self.rows >= 3                     # small buses have no priority row

    def is_priority_seat(self, label):
        row, col = self.seat_to_index(label)
        return self.has_priority_row() and row == 0

    def free_normal_seats(self):
        """Free seats that are not in the priority row."""
        first_row = 0
        if self.has_priority_row():
            first_row = 1                         # skip row 1
        count = 0
        for row in range(first_row, self.rows):
            for col in range(self.seats_per_row):
                if self.seats[row][col] is None:
                    count += 1
        return count

    def can_sit(self, label, passenger):
        """Row 1 is for priority passengers, unless every other seat is already taken."""
        if passenger.priority or not self.is_priority_seat(label):
            return True
        return self.free_normal_seats() == 0

    def show_seats(self):
        half = self.seats_per_row // 2            # the aisle comes after this many seats
        header = "     "                          # as wide as the row number part below
        for col in range(self.seats_per_row):
            if col == half and col > 0:
                header += "  "                    # aisle
            header += "  " + chr(ord("A") + col) + " "
        print(header.rstrip())
        for row in range(self.rows):
            line = str(row + 1).rjust(2) + "   "
            for col in range(self.seats_per_row):
                if col == half and col > 0:
                    line += "  "                  # aisle
                mark = self.seats[row][col]       # "M", "F", "O" or None
                if mark is None and self.has_priority_row() and row == 0:
                    mark = "P"                    # free priority seat
                elif mark is None:
                    mark = " "                    # free seat
                line += " [" + mark + "]"
            print(line)
        if self.has_priority_row():
            print("[ ] free   [P] priority (free)   [M] male   [F] female   [O] other")
        else:
            print("[ ] free   [M] male   [F] female   [O] other")

    def __str__(self):
        when = self.departure.strftime("%d %b %Y, %H:%M")
        return (f"Bus {self.number} ({self.bus_type}) | {self.source} -> {self.destination} | Departs: {when} | "
                f"Fare: {self.fare} | Available: {self.free_seats}/{self.rows * self.seats_per_row}")


class Ticket:
    next_id = 1001                   # shared by all tickets, so every ID is different

    def __init__(self, passenger, bus, seat):
        self.id = "TKT" + str(Ticket.next_id)
        Ticket.next_id += 1
        self.passenger = passenger
        self.bus = bus
        self.seat = seat
        self.fare = bus.fare         # the price paid, even if the bus fare changes later
        self.gst = round(self.fare * GST_RATES[bus.bus_type] / 100, 2)   # GST on this ticket
        self.status = "CONFIRMED"
        self.refund = 0
        self.booking = None          # set by Booking

    def cancel(self, refund_percent):
        if self.status == "CANCELLED":
            raise ValueError("Ticket " + self.id + " is already cancelled")
        self.status = "CANCELLED"
        self.refund = round((self.fare + self.gst) * refund_percent / 100, 2)   # GST is refunded too

    def __str__(self):
        return (f"{self.id} | {self.passenger.name} | {self.bus.number} {self.bus.source} -> "
                f"{self.bus.destination} | Seat {self.seat} | ₹{self.fare} | {self.status}")


class Booking:
    """One purchase: one or more tickets on the same bus."""
    next_id = 5001

    # Which status can change to which. Any other change is refused.
    ALLOWED_MOVES = {
        "PENDING_PAYMENT": ["CONFIRMED", "PAYMENT_FAILED"],
        "CONFIRMED": ["CANCELLED"],
        "PAYMENT_FAILED": [],
        "CANCELLED": [],
    }

    def __init__(self, tickets):
        self.id = "BKG" + str(Booking.next_id)
        Booking.next_id += 1
        self.tickets = tickets
        self.bus = tickets[0].bus
        self.status = "PENDING_PAYMENT"       # seats are held until it is paid
        self.payment = None
        for ticket in tickets:
            ticket.booking = self

    def change_status(self, new_status):
        if new_status not in Booking.ALLOWED_MOVES[self.status]:
            raise ValueError("Booking " + self.id + " is " + self.status + ", so it can't become " + new_status)
        self.status = new_status

    def total_fare(self):
        """Fare + GST for all tickets."""
        total = 0
        for ticket in self.tickets:
            total += ticket.fare + ticket.gst
        return round(total, 2)

    def total_gst(self):
        total = 0
        for ticket in self.tickets:
            total += ticket.gst
        return round(total, 2)

    def active_tickets(self):
        active = []
        for ticket in self.tickets:
            if ticket.status == "CONFIRMED":
                active.append(ticket)
        return active

    def __str__(self):
        text = f"{self.id} | {len(self.tickets)} ticket(s) | Total: ₹{self.total_fare():.2f} | {self.status}"
        for ticket in self.tickets:
            text += "\n  " + str(ticket)
        return text


class Payment:
    """Simulated payment: only the name of the method is stored, never card or UPI details."""
    next_id = 7001

    def __init__(self, booking, method):
        clean_method = None
        for valid in PAYMENT_METHODS:
            if method.strip().lower() == valid.lower():
                clean_method = valid
        if clean_method is None:
            raise ValueError("Payment method must be UPI, Card or Net Banking")
        self.id = "PAY" + str(Payment.next_id)
        Payment.next_id += 1
        self.booking = booking
        self.method = clean_method
        self.amount = booking.total_fare()    # taken from the booking, never typed in
        self.status = "PENDING"


def format_e_ticket(booking):
    """Returns the e-ticket as text."""
    bus = booking.bus
    name_width = 6
    for ticket in booking.tickets:
        if len(ticket.passenger.name) + 2 > name_width:
            name_width = len(ticket.passenger.name) + 2

    line = "-" * (40 + name_width)
    text = "=" * len(line) + "\n" + "E-TICKET".center(len(line)) + "\n" + "=" * len(line) + "\n"
    text += "Booking ID    : " + booking.id + "\n"
    text += "Payment       : " + booking.payment.id + " (" + booking.payment.method + ")\n"
    text += "Bus           : " + bus.number + "\n"
    text += "Route         : " + bus.source + " -> " + bus.destination + "\n"
    text += "Departure     : " + bus.departure.strftime("%d %b %Y, %H:%M") + "\n"
    text += "Contact phone : " + booking.tickets[0].passenger.phone + "\n"
    text += line + "\n"
    text += "Ticket   Seat  " + "Name".ljust(name_width) + "Age  Gender  Fare  Status\n"
    text += line + "\n"
    for t in booking.tickets:
        p = t.passenger
        text += (t.id.ljust(9) + t.seat.ljust(6) + p.name.ljust(name_width) + str(p.age).ljust(5)
                 + p.gender.ljust(8) + ("₹" + str(t.fare)).ljust(6) + t.status + "\n")
    text += line + "\n"
    gst = booking.total_gst()
    text += f"Fare          : ₹{booking.total_fare() - gst:.2f}\n"
    if gst > 0:
        half_rate = GST_RATES[bus.bus_type] / 2           # 5% -> 2.5% each
        cgst = round(gst / 2, 2)
        sgst = round(gst - cgst, 2)                       # so CGST + SGST always add up to the GST
        text += f"CGST {half_rate}%     : ₹{cgst:.2f}\n"
        text += f"SGST {half_rate}%     : ₹{sgst:.2f}\n"
    else:
        text += "GST           : Nil (" + bus.bus_type + ")\n"
    text += f"Total paid    : ₹{booking.payment.amount:.2f}\n"
    text += "=" * len(line)
    return text