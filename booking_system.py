"""BusTicketBooking: all the buses, bookings and payments, and the rules that connect them."""
from datetime import datetime

from data_structures import MinHeap, Queue, Stack, merge_sort
from models import Booking, Bus, Passenger, Payment, SeatSelection, Ticket, require


class BusTicketBooking:
    # sort_by option -> key function for merge_sort
    SORT_KEYS = {
        "time": lambda bus: bus.departure,
        "fare": lambda bus: (bus.fare, bus.departure),   # same fare: earlier bus first
    }
    # (at least this many hours before departure, refund percent), longest first
    REFUND_RULES = [(24, 100), (6, 50), (0, 0)]

    def __init__(self):
        self.buses = []              # in the order they were added
        # Dictionaries, so every lookup by ID, phone or trip is O(1) instead of a scan.
        self.buses_by_number = {}
        self.tickets = {}
        self.bookings = {}
        self.bookings_by_phone = {}  # contact phone -> [Booking, ...], oldest first
        self.payments = {}           # failed ones included
        self.trip_index = {}         # (source, destination, date) -> [Bus, ...]

    # --- Buses and look-ups ---

    @staticmethod
    def _city_key(city):
        # The one place that normalises city names, so the trip index and the route graph always agree.
        return city.strip().lower()

    @classmethod
    def _trip_key(cls, source, destination, date):
        return cls._city_key(source), cls._city_key(destination), date

    def add_bus(self, bus):
        require(bus, Bus, "bus must be a Bus")
        if bus.bus_number in self.buses_by_number:
            raise ValueError(f"Bus {bus.bus_number} already exists")
        self.buses.append(bus)
        self.buses_by_number[bus.bus_number] = bus
        key = self._trip_key(bus.source, bus.destination, bus.departure.date())
        self.trip_index.setdefault(key, []).append(bus)

    @staticmethod
    def _find(records, record_id, kind, type_message):
        # Ignores case and spaces: " bkg5001" finds "BKG5001".
        require(record_id, str, type_message)
        record_id = record_id.strip().upper()
        if record_id not in records:
            raise ValueError(f"{kind} {record_id} not found")
        return records[record_id]

    def get_bus(self, bus_number):
        return self._find(self.buses_by_number, bus_number, "Bus", "Bus number must be text, e.g. 'TN01'")

    def get_booking(self, booking_id):
        return self._find(self.bookings, booking_id, "Booking", "Booking ID must be text")

    def get_ticket(self, ticket_id):
        return self._find(self.tickets, ticket_id, "Ticket", "Ticket ID must be text")

    def view_all_buses(self):
        if not self.buses:
            print("No buses available")
        for bus in self.buses:
            print(bus)

    # --- Searching and sorting ---

    def _city_keys(self, source, destination):
        for city in (source, destination):
            require(city, str, "Source and destination must be text")
        return self._city_key(source), self._city_key(destination)

    def search_by_route(self, source, destination):
        # Linear search, O(n). search_trips uses the trip index instead.
        route = self._city_keys(source, destination)
        return [bus for bus in self.buses if (bus.source.lower(), bus.destination.lower()) == route]

    def search_trips(self, source, destination, date, sort_by="time"):
        # O(1) to find the k matching buses, then O(k log k) to sort only those.
        for value in (source, destination, date, sort_by):
            require(value, str, "Source, destination, date and sort_by must be text")
        sort_by = sort_by.strip().lower()
        if sort_by not in self.SORT_KEYS:
            raise ValueError(f"sort_by must be one of: {', '.join(self.SORT_KEYS)}")
        # get, not setdefault: a search must not add empty keys to the index.
        trips = self.trip_index.get(self._trip_key(source, destination, Bus.parse_date(date)), [])
        return merge_sort([bus for bus in trips if not bus.has_departed()], key=self.SORT_KEYS[sort_by])

    def sort_by_fare(self):
        return merge_sort(self.buses, key=lambda bus: bus.fare)

    def search_by_max_fare(self, budget):
        # Binary search for a boundary: the last bus with fare <= budget. O(log n) after sorting.
        require(budget, (int, float), "Budget must be a number")
        buses = self.sort_by_fare()
        low, high = 0, len(buses) - 1
        while low <= high:
            mid = (low + high) // 2
            if buses[mid].fare <= budget:
                low = mid + 1        # fits, but a later bus might fit too
            else:
                high = mid - 1
        return buses[:low]           # everything before low fits the budget

    def cheapest_buses(self, k):
        # O(n log k), against O(n log n) to sort them all. Cheapest first, ties by departure.
        require(k, int, "k must be a whole number")
        if k < 1:
            raise ValueError("k must be at least 1")
        key = self.SORT_KEYS["fare"]
        # The best k so far, WORST on top: the reversed key turns the min-heap into a max-heap.
        # A datetime can't be negated, but datetime.min - departure is smaller for a later bus.
        best = MinHeap(key=lambda bus: (-bus.fare, datetime.min - bus.departure))
        for bus in self.buses:
            if bus.has_departed():
                continue
            if len(best) < k:
                best.push(bus)
            elif key(bus) < key(best.peek()):
                best.pop()
                best.push(bus)
        worst_first = [best.pop() for _ in range(len(best))]
        return worst_first[::-1]

    # --- Route planning ---
    # A Bus has no arrival time, so these don't check that one bus arrives before the next one leaves.

    def build_route_graph(self):
        # Adjacency list: city -> [(next city, Bus), ...], one directed edge per bus. O(n).
        # Rebuilt for each search: buses depart as time passes, so a stored graph would go out of date.
        graph = {}
        for bus in self.buses:
            if not bus.has_departed():
                edge = (self._city_key(bus.destination), bus)
                graph.setdefault(self._city_key(bus.source), []).append(edge)
        return graph

    def _route_ends(self, source, destination):
        source, destination = self._city_keys(source, destination)
        if source == destination:
            raise ValueError("Source and destination cannot be the same")
        return source, destination

    @staticmethod
    def _rebuild_path(came_from, source, destination):
        # Walk backwards from the destination, then reverse into travel order.
        buses = []
        city = destination
        while city != source:
            city, bus = came_from[city]
            buses.append(bus)
        return buses[::-1]

    def fewest_changes(self, source, destination):
        # BFS, O(V + E): cities are reached level by level, so the first route found has the fewest buses.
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
                visited.add(next_city)
                came_from[next_city] = (city, bus)
                if next_city == destination:
                    return self._rebuild_path(came_from, source, destination)
                to_explore.enqueue(next_city)
        return []

    def cheapest_route(self, source, destination):
        # Dijkstra, O((V + E) log V): returns (buses, total fare), or ([], 0) if there is no route.
        # Relies on fares never being negative, which Bus checks.
        source, destination = self._route_ends(source, destination)
        graph = self.build_route_graph()
        best = {source: 0}           # city -> cheapest fare known so far
        came_from = {}
        to_explore = MinHeap(key=lambda entry: entry[0])     # (total fare so far, city)
        to_explore.push((0, source))
        while not to_explore.is_empty():
            total, city = to_explore.pop()
            if total > best[city]:
                continue             # stale: a cheaper way here was found after this was pushed
            if city == destination:  # checked on pop, not on push: only now is its fare final
                return self._rebuild_path(came_from, source, destination), total
            for next_city, bus in graph.get(city, []):
                new_total = total + bus.fare
                if next_city not in best or new_total < best[next_city]:
                    best[next_city] = new_total
                    came_from[next_city] = (city, bus)
                    to_explore.push((new_total, next_city))
        return [], 0

    # --- Booking and payment ---

    @staticmethod
    def _check_not_departed(bus):
        if bus.has_departed():
            raise ValueError(f"Bus {bus.bus_number} has already departed")

    def book_ticket(self, bus_number, passenger, seat_label):
        bus = self.get_bus(bus_number)
        self._check_not_departed(bus)
        # Checked before book_seat, or a bad passenger would leave the seat booked with no ticket.
        require(passenger, Passenger, "passenger must be a Passenger")
        ticket = Ticket(passenger, bus, bus.book_seat(seat_label))
        self.tickets[ticket.ticket_id] = ticket
        return ticket

    def book_selection(self, selection, passengers):
        # All or nothing: books every picked seat, in order, or leaves the bus exactly as it was.
        require(selection, SeatSelection, "selection must be a SeatSelection")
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
        for passenger in passengers:
            require(passenger, Passenger, "passengers must contain only Passenger objects")

        booked = Stack()             # only the seats THIS call has booked, so only those are released
        try:
            for seat in seats:
                booked.push(bus.book_seat(seat))
            # Tickets come after all the seats, so a seat that fails uses up no ticket IDs.
            tickets = [Ticket(passenger, bus, seat) for passenger, seat in zip(passengers, seats)]
            booking = Booking(tickets)
        except Exception:
            while not booked.is_empty():     # rollback, newest first
                bus.free_seat(booked.pop())
            raise

        # Saved only now that everything has worked.
        for ticket in tickets:
            self.tickets[ticket.ticket_id] = ticket
        self.bookings[booking.booking_id] = booking
        self.bookings_by_phone.setdefault(passengers[0].phone_number, []).append(booking)
        return booking

    def my_bookings(self, phone):
        # Newest first, whatever their status. [::-1] copies, so the caller can't change the index.
        require(phone, str, "Phone number must be text")
        return self.bookings_by_phone.get(phone.strip(), [])[::-1]

    def pay(self, booking_id, method, confirm):
        # Simulated: confirm=True means the payment went through, False means it failed.
        booking = self.get_booking(booking_id)
        require(confirm, bool, "confirm must be True or False")      # text such as "no" would count as true
        payment = Payment(booking, method)
        freed = [] if confirm else booking.confirmed_seats()     # read now: fail_payment cancels the tickets
        if confirm:
            booking.confirm_payment()
            payment.status = Payment.SUCCESS
            booking.payment = payment
        else:
            booking.fail_payment()
            payment.status = Payment.FAILED
        self.payments[payment.payment_id] = payment
        self._offer_seats(booking.bus, freed)
        return payment

    # --- Waiting list ---

    def _offer_seats(self, bus, seats):
        # Gives each freed seat to the next person waiting, as a new booking they still have to pay for.
        for seat in seats:
            if bus.waiting_list.is_empty() or bus.has_departed():
                return
            selection = SeatSelection(bus)
            selection.pick(seat)
            self.book_selection(selection, [bus.waiting_list.peek()])
            bus.waiting_list.dequeue()       # only after booking worked, so an error can't lose them

    def join_waiting_list(self, bus_number, passenger):
        # Returns the passenger's position, counting from 1.
        bus = self.get_bus(bus_number)
        require(passenger, Passenger, "passenger must be a Passenger")
        self._check_not_departed(bus)
        if bus.available_seats > 0:
            raise ValueError(f"Bus {bus.bus_number} still has {bus.available_seats} seat(s) available")
        if any(waiting.phone_number == passenger.phone_number for waiting in bus.waiting_list):
            raise ValueError(f"This phone number is already on the waiting list for bus {bus.bus_number}")
        bus.waiting_list.enqueue(passenger)
        return len(bus.waiting_list)

    def leave_waiting_list(self, bus_number, phone):
        bus = self.get_bus(bus_number)
        require(phone, str, "Phone number must be text")
        for passenger in bus.waiting_list:
            if passenger.phone_number == phone.strip():
                bus.waiting_list.remove(passenger)       # safe while looping only because we return at once
                return passenger
        raise ValueError(f"This phone number is not on the waiting list for bus {bus.bus_number}")

    # --- Cancellation and refunds ---

    @staticmethod
    def refund_percent(time_left):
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
        freed = booking.confirmed_seats()
        refund = booking.cancel(percent)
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
        # cancel() before free_seat: if it was already cancelled, its seat may belong to someone else now.
        ticket.cancel(0 if booking is None else percent)     # no booking: nothing was paid, so no refund
        ticket.bus.free_seat(ticket.seat_label)
        if booking is not None and not booking.confirmed_seats():
            booking._move_to(Booking.CANCELLED)              # that was its last ticket
        self._offer_seats(ticket.bus, [ticket.seat_label])
        return ticket
