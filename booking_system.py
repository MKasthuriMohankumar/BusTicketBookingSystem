# The main system: buses, searching, booking, payment, cancelling, waiting list and routes.

from datetime import datetime
from data_structures import Stack, Queue, MinHeap, merge_sort
from models import Ticket, Booking, Payment, parse_date


def by_time(bus):
    return bus.departure


def by_fare(bus):
    return (bus.fare, bus.departure)     # same fare: the earlier bus comes first


PRIORITY_MESSAGE = ("Row 1 is for priority passengers (elderly, pregnant or differently abled). "
                    "Please choose another seat")


def edge_time(edge):
    return edge[1].departure             # edge is (next city, bus)


class BookingSystem:
    def __init__(self):
        self.buses = []              # every bus, in the order it was added
        self.buses_by_number = {}    # "TN01" -> Bus, O(1) lookup
        self.trip_index = {}         # (from, to, date) -> list of buses, O(1) search
        self.tickets = {}            # "TKT1001" -> Ticket
        self.bookings = {}           # "BKG5001" -> Booking
        self.bookings_by_phone = {}  # phone -> list of that customer's bookings
        self.payments = {}           # "PAY7001" -> Payment

    # ---------- Buses ----------

    def add_bus(self, bus):
        if bus.number in self.buses_by_number:
            raise ValueError("Bus " + bus.number + " already exists")
        self.buses.append(bus)
        self.buses_by_number[bus.number] = bus
        key = (bus.source.lower(), bus.destination.lower(), bus.departure.date())
        if key not in self.trip_index:
            self.trip_index[key] = []
        self.trip_index[key].append(bus)

    def get_bus(self, number):
        number = number.strip().upper()
        if number not in self.buses_by_number:
            raise ValueError("Bus " + number + " not found")
        return self.buses_by_number[number]

    def get_booking(self, booking_id):
        booking_id = booking_id.strip().upper()
        if booking_id not in self.bookings:
            raise ValueError("Booking " + booking_id + " not found")
        return self.bookings[booking_id]

    def get_ticket(self, ticket_id):
        ticket_id = ticket_id.strip().upper()
        if ticket_id not in self.tickets:
            raise ValueError("Ticket " + ticket_id + " not found")
        return self.tickets[ticket_id]

    # ---------- Searching ----------

    def search(self, source, destination, date_text, sort_by):
        """Buses on one route and day that haven't left, sorted by 'time' or 'fare'."""
        key = (source.strip().lower(), destination.strip().lower(), parse_date(date_text))
        found = []
        for bus in self.trip_index.get(key, []):     # O(1) to find the route
            if not bus.has_departed():
                found.append(bus)
        if sort_by == "fare":
            return merge_sort(found, by_fare)
        return merge_sort(found, by_time)

    def cheapest_buses(self, k):
        """The k cheapest buses that haven't left, using my heap."""
        heap = MinHeap()             # ranked by base fare, without GST
        for bus in self.buses:
            if not bus.has_departed():
                heap.push(by_fare(bus), bus)
        result = []
        while not heap.is_empty() and len(result) < k:
            priority, bus = heap.pop()
            result.append(bus)
        return result

    # ---------- Booking and payment ----------

    def check_priority(self, bus, seats, passengers):
        """Raises an error if any passenger may not sit in their priority seat."""
        for i in range(len(seats)):
            if not bus.can_sit(seats[i], passengers[i]):
                raise ValueError(PRIORITY_MESSAGE)

    def book(self, bus, seats, passengers):
        """All or nothing: books every seat, or none of them. The booking waits for payment."""
        if bus.has_departed():
            raise ValueError("Bus " + bus.number + " has already departed")
        if len(seats) == 0:
            raise ValueError("No seats picked")
        if len(seats) != len(passengers):
            raise ValueError("Each seat needs one passenger")
        self.check_priority(bus, seats, passengers)   # before any seat is booked

        booked = Stack()             # the seats booked so far, so they can be undone
        try:
            for i in range(len(seats)):
                booked.push(bus.book_seat(seats[i], passengers[i].gender))
        except ValueError:
            while not booked.is_empty():          # undo, newest first
                bus.free_seat(booked.pop())
            raise                                 # tell the caller it failed

        tickets = []
        for i in range(len(seats)):
            tickets.append(Ticket(passengers[i], bus, booked.items[i]))
        booking = Booking(tickets)

        for ticket in tickets:
            self.tickets[ticket.id] = ticket
        self.bookings[booking.id] = booking
        phone = passengers[0].phone              # the first passenger is the contact
        if phone not in self.bookings_by_phone:
            self.bookings_by_phone[phone] = []
        self.bookings_by_phone[phone].append(booking)
        return booking

    def pay(self, booking_id, method, confirm):
        """Simulated payment. confirm=True means it worked, False means it failed."""
        booking = self.get_booking(booking_id)
        if booking.status != "PENDING_PAYMENT":
            raise ValueError("Booking " + booking.id + " is not waiting for payment")
        payment = Payment(booking, method)
        self.payments[payment.id] = payment

        if confirm:
            booking.change_status("CONFIRMED")
            payment.status = "SUCCESS"
            booking.payment = payment
        else:
            booking.change_status("PAYMENT_FAILED")
            payment.status = "FAILED"
            freed = []
            for ticket in booking.active_tickets():
                ticket.cancel(0)
                booking.bus.free_seat(ticket.seat)
                freed.append(ticket.seat)
            self.offer_seats(booking.bus, freed)
        return payment

    def my_bookings(self, phone):
        bookings = self.bookings_by_phone.get(phone.strip(), [])
        return bookings[::-1]        # a new list, newest first

    # ---------- Cancelling ----------

    def refund_percent(self, bus):
        hours_left = (bus.departure - datetime.now()).total_seconds() / 3600
        if hours_left <= 0:
            raise ValueError("Bus " + bus.number + " has already departed")
        if hours_left >= 24:
            return 100
        if hours_left >= 6:
            return 50
        return 0

    def cancel_booking(self, booking_id):
        """Cancels every ticket still active and returns the refund."""
        booking = self.get_booking(booking_id)
        percent = self.refund_percent(booking.bus)
        booking.change_status("CANCELLED")       # first: refuses anything that isn't CONFIRMED
        refund = 0
        freed = []
        for ticket in booking.active_tickets():
            ticket.cancel(percent)
            booking.bus.free_seat(ticket.seat)
            refund += ticket.refund              # includes GST (see Ticket.cancel)
            freed.append(ticket.seat)
        self.offer_seats(booking.bus, freed)
        return round(refund, 2)

    def cancel_ticket(self, ticket_id):
        ticket = self.get_ticket(ticket_id)
        booking = ticket.booking
        if booking.status != "CONFIRMED":
            raise ValueError("Only tickets of paid bookings can be cancelled")
        percent = self.refund_percent(ticket.bus)
        ticket.cancel(percent)                   # first: refuses a ticket already cancelled
        ticket.bus.free_seat(ticket.seat)
        if len(booking.active_tickets()) == 0:   # that was the last ticket
            booking.change_status("CANCELLED")
        self.offer_seats(ticket.bus, [ticket.seat])
        return ticket

    # ---------- Waiting list ----------

    def join_waiting_list(self, bus, passenger):
        """Returns the passenger's place in the queue."""
        if bus.has_departed():
            raise ValueError("Bus " + bus.number + " has already departed")
        if bus.free_seats > 0:
            raise ValueError("Bus " + bus.number + " still has free seats")
        for waiting in bus.waiting_list.to_list():
            if waiting.phone == passenger.phone:
                raise ValueError("This phone number is already on the waiting list")
        bus.waiting_list.enqueue(passenger)
        return bus.waiting_list.size()

    def leave_waiting_list(self, bus_number, phone):
        bus = self.get_bus(bus_number)
        for waiting in bus.waiting_list.to_list():
            if waiting.phone == phone.strip():
                bus.waiting_list.remove(waiting)
                return waiting
        raise ValueError("This phone number is not on the waiting list")

    def offer_seats(self, bus, seats):
        """Each freed seat goes to the next person waiting, as a booking they still have to pay for."""
        for seat in seats:
            if bus.waiting_list.is_empty() or bus.has_departed():
                return
            passenger = bus.waiting_list.head.value      # look at the first person, without removing them
            if not bus.can_sit(seat, passenger):
                continue                                 # a priority seat they may not have: leave it free
            bus.waiting_list.dequeue()
            self.book(bus, [seat], [passenger])

    # ---------- Route planning (graph) ----------
    # Cities are nodes and buses are one-way edges. Buses have no arrival time,
    # so these searches can't check that a connection really works.

    def build_graph(self):
        """city -> list of (next city, bus). Built again for each search, as buses depart over time."""
        graph = {}
        for bus in self.buses:
            if bus.has_departed():
                continue
            start = bus.source.lower()
            if start not in graph:
                graph[start] = []
            graph[start].append((bus.destination.lower(), bus))
        # Earliest bus first in each city's list, so when two routes tie,
        # BFS reaches the next city by the earliest bus.
        for city in graph:
            graph[city] = merge_sort(graph[city], edge_time)
        return graph

    def direct_buses(self, source, destination):
        """Every bus that hasn't left going straight from source to destination, earliest first."""
        start = source.strip().lower()
        goal = destination.strip().lower()
        found = []
        for next_city, bus in self.build_graph().get(start, []):
            if next_city == goal:
                found.append(bus)
        return found

    def make_path(self, came_from, start, goal):
        """Walks back from the goal to the start, then reverses the list."""
        buses = []
        city = goal
        while city != start:
            city, bus = came_from[city]
            buses.append(bus)
        buses.reverse()
        return buses

    def fewest_changes(self, source, destination):
        """BFS with my queue: the route with the fewest buses. [] if there is none."""
        start = source.strip().lower()
        goal = destination.strip().lower()
        if start == goal:
            raise ValueError("Source and destination cannot be the same")
        graph = self.build_graph()

        queue = Queue()
        queue.enqueue(start)
        visited = {start}            # so a loop like Chennai <-> Madurai doesn't run forever
        came_from = {}               # city -> (previous city, bus taken)
        while not queue.is_empty():
            city = queue.dequeue()
            if city == goal:
                return self.make_path(came_from, start, goal)
            for next_city, bus in graph.get(city, []):
                if next_city not in visited:
                    visited.add(next_city)
                    came_from[next_city] = (city, bus)
                    queue.enqueue(next_city)
        return []

    def cheapest_route(self, source, destination):
        """Dijkstra with my heap: the route with the lowest total fare, as (buses, total)."""
        start = source.strip().lower()
        goal = destination.strip().lower()
        if start == goal:
            raise ValueError("Source and destination cannot be the same")
        graph = self.build_graph()

        best = {start: 0}            # cheapest total found so far for each city
        came_from = {}
        heap = MinHeap()
        heap.push(0, start)
        while not heap.is_empty():
            total, city = heap.pop()
            if total > best[city]:
                continue             # an old entry: a cheaper way here was found later
            if city == goal:
                return self.make_path(came_from, start, goal), total
            for next_city, bus in graph.get(city, []):
                new_total = total + bus.fare     # base fare, without GST
                if next_city not in best or new_total < best[next_city]:
                    best[next_city] = new_total
                    came_from[next_city] = (city, bus)
                    heap.push(new_total, next_city)
        return [], 0