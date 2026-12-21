from datetime import timedelta

import pytest

from booking_system import BusTicketBooking
from conftest import ASHA, HARI, RAVI, Desk, leaves_in, make_bus, numbers
from models import Booking, Passenger, Ticket


def make_system(*buses):
    system = BusTicketBooking()
    for bus in buses:
        system.add_bus(bus)
    return system


# --- Buses and look-ups ---

def test_add_and_get_bus_ignore_case_and_spaces():
    system = make_system(make_bus("TN01"))
    assert system.get_bus(" tn01 ") is system.buses[0]
    with pytest.raises(ValueError, match="Bus TN01 already exists"):
        system.add_bus(make_bus(" tn01"))
    assert len(system.buses) == 1
    with pytest.raises(TypeError):
        system.add_bus("TN03")


def test_unknown_ids_are_rejected(desk):
    for find, record_id in [(desk.system.get_bus, "TN99"), (desk.system.get_booking, "BKG9999"),
                            (desk.system.get_ticket, "TKT9999")]:
        with pytest.raises(ValueError, match=f"{record_id} not found"):
            find(record_id)
        with pytest.raises(TypeError, match="must be text"):
            find(101)


# --- Searching and sorting ---

@pytest.fixture
def trips():
    # Added out of time order on purpose. TN03 has the same fare as TN01 but leaves earlier.
    return make_system(make_bus("TN01"), make_bus("TN02", time="23:00", fare=500), make_bus("TN03", time="9:00"),
                       make_bus("TN04", date="21-12-2099", fare=400), make_bus("TN05", "Salem", "Erode", fare=120))


@pytest.mark.parametrize("search, expected", [
    (("Chennai", "Madurai", "20-12-2099"), ["TN03", "TN01", "TN02"]),
    ((" CHENNAI ", "madurai", " 20-12-2099 ", " FARE "), ["TN02", "TN03", "TN01"]),     # ties in time order
    (("Chennai", "Madurai", "21-12-2099"), ["TN04"]),
    (("Madurai", "Chennai", "20-12-2099"), []),              # direction matters
    (("Chennai", "Madurai", "25-12-2099"), []),
])
def test_search_trips(trips, search, expected):
    keys = len(trips.trip_index)
    assert numbers(trips.search_trips(*search)) == expected
    assert len(trips.trip_index) == keys                     # a search adds no empty keys


def test_search_trips_rejects_bad_input_and_hides_departed_buses(trips):
    for bad in [("Chennai", "Madurai", "31-02-2099"), ("Chennai", "Madurai", "20-12-2099", "seats")]:
        with pytest.raises(ValueError):
            trips.search_trips(*bad)
    with pytest.raises(TypeError):
        trips.search_trips("Chennai", 101, "20-12-2099")
    leaves_in(trips.get_bus("TN03"), -1)
    assert numbers(trips.search_trips("Chennai", "Madurai", "20-12-2099")) == ["TN01", "TN02"]


def test_search_by_route(trips):
    assert numbers(trips.search_by_route(" chennai ", "MADURAI")) == ["TN01", "TN02", "TN03", "TN04"]
    assert trips.search_by_route("Madurai", "Chennai") == []


def test_sort_by_fare_does_not_change_the_display_order(trips):
    assert numbers(trips.sort_by_fare()) == ["TN05", "TN04", "TN02", "TN01", "TN03"]
    assert numbers(trips.buses) == ["TN01", "TN02", "TN03", "TN04", "TN05"]


@pytest.mark.parametrize("budget", [100, 120, 450, 650, 5000])
def test_search_by_max_fare_matches_a_simple_scan(trips, budget):
    assert trips.search_by_max_fare(budget) == [bus for bus in trips.sort_by_fare() if bus.fare <= budget]


def test_cheapest_buses_breaks_ties_by_departure():
    system = make_system(make_bus("TN01"), make_bus("TN02", time="06:30", fare=800), make_bus("TN03", time="23:00"),
                         make_bus("TN04", time="22:30", fare=750), make_bus("TN05", time="9:00"),
                         make_bus("TN06", time="08:00", fare=120))
    assert numbers(system.cheapest_buses(3)) == ["TN06", "TN05", "TN01"]     # TN03 ties, but leaves later
    for k in range(1, 8):                                    # 7 is more than there are
        assert system.cheapest_buses(k) == sorted(system.buses, key=lambda b: (b.fare, b.departure))[:k]
    leaves_in(system.get_bus("TN06"), -1)
    assert numbers(system.cheapest_buses(1)) == ["TN05"]


@pytest.mark.parametrize("k, error", [(0, ValueError), (-1, ValueError), ("3", TypeError), (2.5, TypeError), (True, TypeError)])
def test_cheapest_buses_rejects_a_bad_k(k, error):
    with pytest.raises(error):
        BusTicketBooking().cheapest_buses(k)


# --- Route planning ---

@pytest.fixture
def network():
    return make_system(make_bus("TN01", "Chennai", "Madurai", fare=900), make_bus("TN02", " CHENNAI ", "Trichy", fare=300),
                       make_bus("TN03", "Trichy", "madurai", fare=250), make_bus("TN04", "Madurai", "Chennai", fare=650),
                       make_bus("TN05", "Salem", "Erode", fare=120))


def test_route_graph_has_one_way_edges_and_skips_departed_buses(network):
    leaves_in(network.get_bus("TN04"), -1)
    graph = {city: [(to, bus.bus_number) for to, bus in edges] for city, edges in network.build_route_graph().items()}
    assert graph == {"chennai": [("madurai", "TN01"), ("trichy", "TN02")], "trichy": [("madurai", "TN03")],
                     "salem": [("erode", "TN05")]}


@pytest.mark.parametrize("source, destination, fewest, cheapest, total", [
    ("Chennai", " MADURAI", ["TN01"], ["TN02", "TN03"], 550),            # BFS and Dijkstra answer different questions
    ("Madurai", "Trichy", ["TN04", "TN02"], ["TN04", "TN02"], 950),      # only by going through Chennai
    ("Trichy", "Erode", [], [], 0),          # not connected; the Chennai <-> Madurai cycle must still end
    ("Erode", "Salem", [], [], 0),           # edges can't be used backwards
])
def test_bfs_and_dijkstra(network, source, destination, fewest, cheapest, total):
    assert numbers(network.fewest_changes(source, destination)) == fewest
    buses, fare = network.cheapest_route(source, destination)
    assert (numbers(buses), fare) == (cheapest, total)


def test_dijkstra_replaces_a_route_when_it_finds_a_cheaper_one():
    system = make_system(make_bus("TN01", "A", "B", fare=500), make_bus("TN02", "A", "C", fare=100),
                         make_bus("TN03", "C", "B", fare=100), make_bus("TN04", "B", "D", fare=50))
    buses, total = system.cheapest_route("A", "D")
    assert (numbers(buses), total) == (["TN02", "TN03", "TN04"], 250)


def test_route_searches_reject_bad_input(network):
    for search in (network.fewest_changes, network.cheapest_route):
        with pytest.raises(ValueError, match="cannot be the same"):
            search("Chennai", " chennai")
        with pytest.raises(TypeError):
            search("Chennai", 5)


# --- Booking ---

def test_a_failed_booking_rolls_back_everything(desk):
    selection = desk.select("1A", "1B", "1C")
    taken = desk.system.book_ticket("TN90", RAVI, "1C")      # someone else takes seat 3 after it was picked
    ids = Ticket.counter, Booking.counter
    with pytest.raises(ValueError, match="1C is already booked"):
        desk.system.book_selection(selection, [ASHA, HARI, RAVI])
    assert [desk.bus.is_available(seat) for seat in ("1A", "1B", "1C")] == [True, True, False]
    assert (taken.status, desk.bus.available_seats) == ("CONFIRMED", 11)
    assert (len(desk.system.tickets), desk.system.bookings, desk.system.my_bookings(ASHA.phone_number)) == (1, {}, [])
    assert (Ticket.counter, Booking.counter) == ids

    selection.undo()
    selection.pick("2A")
    booking = desk.system.book_selection(selection, [ASHA, HARI, RAVI])
    assert [(t.seat_label, t.passenger.name) for t in booking.tickets] == [("1A", "Asha"), ("1B", "Hari"), ("2A", "Ravi")]
    assert (booking.status, desk.bus.available_seats) == ("PENDING_PAYMENT", 8)


def test_book_selection_rejects_bad_passengers(desk):
    for labels, people in [(["1A", "1B"], [ASHA]), (["1A"], ["Asha"]), ([], [])]:
        with pytest.raises((ValueError, TypeError)):
            desk.system.book_selection(desk.select(*labels), people)
    with pytest.raises(TypeError):
        desk.system.book_ticket("TN90", "Asha", "1A")
    assert desk.bus.available_seats == 12


def test_a_departed_bus_cannot_be_booked_or_cancelled(desk):
    booking = desk.buy("1A")
    selection = desk.select("1B")
    leaves_in(desk.bus, -1)
    for action, args in [(desk.system.book_ticket, ("TN90", ASHA, "1B")), (desk.system.book_selection, (selection, [ASHA])),
                         (desk.system.cancel_booking, (booking.booking_id,)),
                         (desk.system.cancel_ticket, (booking.tickets[0].ticket_id,)),
                         (desk.system.join_waiting_list, ("TN90", HARI))]:
        with pytest.raises(ValueError, match="Bus TN90 has already departed"):
            action(*args)
    assert (booking.status, booking.refund_amount, desk.bus.available_seats) == ("CONFIRMED", 0, 11)


def test_my_bookings_are_newest_first_under_the_first_passengers_phone(desk):
    older, newer = desk.hold("1A", "1B"), desk.hold("1C")
    desk.system.pay(newer.booking_id, "UPI", False)          # still listed
    assert desk.system.my_bookings(f" {ASHA.phone_number} ") == [newer, older]
    assert desk.system.my_bookings(HARI.phone_number) == []
    desk.system.my_bookings(ASHA.phone_number).clear()       # a copy, so the index is unaffected
    assert len(desk.system.my_bookings(ASHA.phone_number)) == 2


# --- Payment ---

def test_successful_payment_confirms_and_cannot_be_repeated(desk):
    booking = desk.hold("1A", "1B")
    payment = desk.system.pay(booking.booking_id, "UPI", True)
    assert (payment.status, booking.status, booking.payment) == ("SUCCESS", "CONFIRMED", payment)
    for confirm in (True, False):
        with pytest.raises(ValueError):
            desk.system.pay(booking.booking_id, "Card", confirm)
    assert (desk.bus.available_seats, list(desk.system.payments.values())) == (10, [payment])


def test_failed_payment_releases_the_seats_once(desk):
    booking = desk.hold("2A", "2B")
    payment = desk.system.pay(booking.booking_id, "Card", False)
    assert (payment.status, booking.status, desk.bus.available_seats) == ("FAILED", "PAYMENT_FAILED", 12)
    assert [ticket.status for ticket in booking.tickets] == ["CANCELLED", "CANCELLED"]
    desk.hold("2A")                                          # another customer takes the seat
    with pytest.raises(ValueError):
        desk.system.pay(booking.booking_id, "Card", False)
    assert not desk.bus.is_available("2A")


def test_rejected_payment_changes_nothing(desk):
    booking = desk.hold("1A")
    with pytest.raises(ValueError):
        desk.system.pay(booking.booking_id, "Cash", True)
    with pytest.raises(TypeError):
        desk.system.pay(booking.booking_id, "UPI", "no")     # text would count as true
    assert (booking.status, desk.system.payments) == ("PENDING_PAYMENT", {})


# --- Cancellation and refunds ---

SECOND = timedelta(seconds=1)


@pytest.mark.parametrize("time_left, percent", [
    (timedelta(hours=24), 100), (timedelta(hours=24) - SECOND, 50),
    (timedelta(hours=6), 50), (timedelta(hours=6) - SECOND, 0), (SECOND, 0),
])
def test_refund_tiers(time_left, percent):
    assert BusTicketBooking.refund_percent(time_left) == percent


@pytest.mark.parametrize("hours, refund", [(48, 1300), (10, 650), (3, 0)])
def test_cancel_booking_refunds_by_time_left(desk, hours, refund):
    booking = desk.buy("1A", "1B")
    leaves_in(desk.bus, hours)
    assert desk.system.cancel_booking(booking.booking_id) == refund
    assert (booking.status, booking.refund_amount, desk.bus.available_seats) == ("CANCELLED", refund, 12)


def test_cancelling_twice_does_not_take_the_new_customers_seat(desk):
    booking = desk.buy("1A")
    desk.system.cancel_booking(booking.booking_id)
    desk.buy("1A")
    with pytest.raises(ValueError):
        desk.system.cancel_booking(booking.booking_id)
    with pytest.raises(ValueError, match="already cancelled"):
        desk.system.cancel_ticket(booking.tickets[0].ticket_id)
    assert not desk.bus.is_available("1A")


def test_cancelling_tickets_one_at_a_time(desk):
    booking = desk.buy("3A", "3B")
    first, last = booking.tickets
    assert desk.system.cancel_ticket(first.ticket_id).refund == 650
    assert (booking.status, last.status) == ("CONFIRMED", "CONFIRMED")
    leaves_in(desk.bus, 10)
    desk.system.cancel_ticket(last.ticket_id)
    assert (booking.status, booking.refund_amount) == ("CANCELLED", 975)     # 100% of one, 50% of the other


def test_an_unpaid_booking_cannot_be_cancelled(desk):
    booking = desk.hold("1A", "1B")
    with pytest.raises(ValueError):
        desk.system.cancel_booking(booking.booking_id)
    with pytest.raises(ValueError, match="until booking .* is paid"):
        desk.system.cancel_ticket(booking.tickets[0].ticket_id)
    assert (booking.status, desk.bus.available_seats) == ("PENDING_PAYMENT", 10)


def test_a_ticket_without_a_payment_has_no_refund(desk):
    ticket = desk.system.book_ticket("TN90", HARI, "2A")
    assert desk.system.cancel_ticket(ticket.ticket_id).refund == 0
    assert desk.bus.available_seats == 12


# --- Waiting list ---

W1, W2, W3 = (Passenger(f"Waiter{n}", 30, "Other", f"900000010{n}") for n in (1, 2, 3))


def test_waiting_list_order_from_joining_to_paying():
    desk = Desk(rows=1, seats_per_row=2)
    system, bus = desk.system, desk.bus

    def waiting():
        return [passenger.name for passenger in bus.waiting_list]

    def latest(passenger):
        booking = system.my_bookings(passenger.phone_number)[0]
        return booking.booking_id, booking.tickets[0].seat_label, booking.status

    first = desk.buy("1A")
    with pytest.raises(ValueError, match="still has 1 seat"):
        system.join_waiting_list("TN90", W1)
    second = desk.buy("1B")

    assert [system.join_waiting_list("tn90", waiter) for waiter in (W1, W2, W3)] == [1, 2, 3]
    with pytest.raises(ValueError, match="already on the waiting list"):
        system.join_waiting_list("TN90", Passenger("Someone Else", 50, "Female", W2.phone_number))
    assert system.leave_waiting_list("TN90", f" {W2.phone_number} ") is W2       # from the middle
    with pytest.raises(ValueError, match="not on the waiting list"):
        system.leave_waiting_list("TN90", W2.phone_number)
    assert system.join_waiting_list("TN90", W2) == 3                             # back in at the end
    assert waiting() == ["Waiter1", "Waiter3", "Waiter2"]

    system.cancel_ticket(second.tickets[0].ticket_id)        # a cancelled ticket: its seat goes to the first person
    booking_id, *offer = latest(W1)
    assert (offer, waiting(), bus.available_seats) == (["1B", "PENDING_PAYMENT"], ["Waiter3", "Waiter2"], 0)
    system.pay(booking_id, "UPI", False)                     # a failed payment: on to the next person
    booking_id, *offer = latest(W3)
    assert (offer, waiting()) == (["1B", "PENDING_PAYMENT"], ["Waiter2"])
    system.pay(booking_id, "UPI", True)
    assert waiting() == ["Waiter2"]                          # paying moves nobody

    system.cancel_booking(first.booking_id)                  # a cancelled booking
    booking_id, *offer = latest(W2)
    assert (offer, waiting()) == (["1A", "PENDING_PAYMENT"], [])
    system.pay(booking_id, "UPI", False)                     # nobody left, so the seat becomes free
    assert (bus.is_available("1A"), bus.available_seats) == (True, 1)


def test_no_seat_is_offered_after_departure():
    desk = Desk(rows=1, seats_per_row=1)
    booking = desk.hold("1A")
    desk.system.join_waiting_list("TN90", W1)
    leaves_in(desk.bus, -1)
    desk.system.pay(booking.booking_id, "UPI", False)
    assert (len(desk.bus.waiting_list), desk.bus.available_seats) == (1, 1)
