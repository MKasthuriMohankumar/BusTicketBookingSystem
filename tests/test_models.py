from datetime import datetime

import pytest

from conftest import ASHA, HARI, Desk, make_bus
from models import Booking, Passenger, Payment, SeatSelection, Ticket, format_e_ticket, make_passengers

GOOD = ("Asha", 18, "Female", "9686525475")


# --- Passenger ---

def test_passenger_is_normalised():
    passenger = Passenger(" Hari ", 30, " male ", " 9123456780 ")
    assert (passenger.name, passenger.gender, passenger.phone_number) == ("Hari", "Male", "9123456780")


@pytest.mark.parametrize("details, error", [
    (("   ", 22, "Female", "4569875632"), "Name must be entered"),
    (("Asha", "18", "Female", "9876543210"), "Age must be a whole number"),
    (("Asha", True, "Female", "9876543210"), "Age must be a whole number"),
    (("Asha", 0, "Male", "9876543210"), "Age must be between 1 and 120"),
    (("Asha", 121, "Male", "9876543210"), "Age must be between 1 and 120"),
    (("Asha", 18, "M", "9876543210"), "Gender must be one of: Male, Female, Other"),
    (("Asha", 18, "Male", "0000"), "Phone number must be exactly 10 digits"),
    (("Asha", 18, "Male", "98abc65475"), "Phone number must be exactly 10 digits"),
    (("Asha", 18, "Male", "²²²²²²²²²²"), "Phone number must be exactly 10 digits"),
])
def test_bad_passenger_is_rejected(details, error):
    with pytest.raises((ValueError, TypeError), match=error):
        Passenger(*details)


@pytest.mark.parametrize("bad, error", [
    (("Barath", -1, "Male", "9876543210"), "Passenger 2: Age must be between 1 and 120"),
    (("Deepa", "18", "Female", "9876543210"), "Passenger 2: Age must be a whole number"),
    (("Asha", 18, "Female"), "Passenger 2: "),               # a missing field
    ((None, 18, "Female", "9686525475"), "Passenger 2: "),
])
def test_make_passengers_says_which_one_is_wrong(bad, error):
    with pytest.raises(ValueError, match=error):
        make_passengers([GOOD, bad])


# --- Bus ---

@pytest.mark.parametrize("change, error", [
    ({"number": " "}, "Bus number must be entered"),
    ({"source": ""}, "Source and destination must be entered"),
    ({"destination": "chennai"}, "cannot be the same"),
    ({"date": "31-02-2099"}, "Date must be a real date as DD-MM-YYYY"),
    ({"date": "2099-12-20"}, "Date must be a real date as DD-MM-YYYY"),
    ({"time": "25:00"}, "Time must be a real 24-hour time"),
    ({"fare": "650"}, "Fare must be a number"),
    ({"fare": -5}, "Fare must be a non-negative number"),
    ({"rows": 2.5}, "must be whole numbers"),
    ({"rows": 0}, "must be positive integers"),
    ({"seats_per_row": 27}, "Seats per row cannot exceed 26"),
])
def test_bad_bus_is_rejected(change, error):
    with pytest.raises((ValueError, TypeError), match=error):
        make_bus(**change)


@pytest.mark.parametrize("label, index", [("1A", (0, 0)), (" 3d ", (2, 3)), ("12D", (11, 3))])
def test_seat_labels_convert_both_ways(label, index):
    bus = make_bus(rows=12)
    assert bus.label_to_index(label) == index
    assert bus.index_to_label(*index) == label.strip().upper()


@pytest.mark.parametrize("label", ["", "A", "3", "D3", "0A", "13A", "1E", "-1A", "1AB", 5])
def test_bad_seat_label_is_rejected(label):
    with pytest.raises((ValueError, TypeError)):
        make_bus(rows=12).label_to_index(label)


def test_booking_and_freeing_a_seat():
    bus = make_bus()
    assert bus.book_seat(" 3c ") == "3C"
    with pytest.raises(ValueError, match="already booked"):
        bus.book_seat("3C")
    assert (bus.is_available("3C"), bus.is_available("1A"), bus.available_seats) == (False, True, 11)
    bus.free_seat("3C")
    with pytest.raises(ValueError, match="not booked"):
        bus.free_seat("3C")
    assert bus.available_seats == 12


def test_seat_map_lines_up_past_row_9(capsys):
    bus = make_bus(rows=10, seats_per_row=2)
    bus.book_seat("10B")
    bus.display_seats()
    lines = capsys.readouterr().out.splitlines()
    assert (lines[0], lines[9], lines[10]) == ("     A   B", " 9  [ ] [ ]", "10  [ ] [X]")


# --- Seat selection ---

def test_selection_undo_is_newest_first_and_skips_rejected_picks():
    bus = make_bus()
    bus.book_seat("2B")
    selection = SeatSelection(bus)
    assert [selection.pick(s) for s in ("1A", " 1b ", "3D")] == ["1A", "1B", "3D"]
    for bad in ("2B", "1a", "9A"):                   # booked, already picked, doesn't exist
        with pytest.raises(ValueError):
            selection.pick(bad)
    assert selection.undo() == "3D"
    assert selection.pick("3D") == "3D"              # an undone seat can be picked again
    assert [selection.undo() for _ in range(3)] == ["3D", "1B", "1A"]
    with pytest.raises(ValueError, match="No seat picks to undo"):
        selection.undo()
    assert bus.available_seats == 11                 # picking books nothing


# --- Ticket and Booking ---

def test_rejected_ticket_uses_no_id():
    bus, before = make_bus(), Ticket.counter
    for args in [("Asha", bus, "1B"), (ASHA, "TN01", "1B"), (ASHA, bus, "9Z")]:
        with pytest.raises((ValueError, TypeError)):
            Ticket(*args)
    assert Ticket(ASHA, bus, "1b").ticket_id == f"TKT{before + 1}"


def test_booking_rejects_bad_tickets():
    bus = make_bus()
    good, cancelled = Ticket(ASHA, bus, "1A"), Ticket(HARI, bus, "1B")
    cancelled.cancel()
    other_bus = Ticket(HARI, make_bus("TN91"), "1A")
    for tickets in ([], [good, "1B"], [good, other_bus], [good, good], [good, cancelled]):
        with pytest.raises((ValueError, TypeError)):
            Booking(tickets)


def test_total_fare_ignores_later_fare_changes(desk):
    booking = desk.hold("1A", "1B")
    desk.bus.fare = 900
    assert booking.total_fare == 1300


def test_state_machine_allows_only_three_moves(desk):
    # Written out here, not read from ALLOWED_MOVES, so a wrong table fails.
    allowed = {("PENDING_PAYMENT", "CONFIRMED"), ("PENDING_PAYMENT", "PAYMENT_FAILED"), ("CONFIRMED", "CANCELLED")}
    statuses = {"PENDING_PAYMENT", "CONFIRMED", "PAYMENT_FAILED", "CANCELLED"}
    booking = desk.hold("1A")
    for start in statuses:
        for end in statuses | {"PAID"}:
            booking.status = start
            if (start, end) in allowed:
                booking._move_to(end)
                assert booking.status == end
            else:
                with pytest.raises(ValueError, match="cannot move"):
                    booking._move_to(end)
                assert booking.status == start


def test_failed_payment_does_not_free_a_resold_seat(desk):
    booking = desk.hold("3A", "3B")
    booking.tickets[0].cancel()                      # directly, as cancel_ticket blocks this before payment
    desk.bus.free_seat("3A")
    desk.system.book_ticket("TN90", HARI, "3A")
    booking.fail_payment()
    assert (desk.bus.is_available("3A"), desk.bus.is_available("3B")) == (False, True)


# --- Payment and e-ticket ---

def test_payment_takes_its_amount_from_the_booking(desk):
    payment = Payment(desk.hold("1A", "1B"), " net banking ")
    assert (payment.method, payment.amount, payment.status) == ("Net Banking", 1300, "PENDING")
    assert isinstance(payment.payment_time, datetime)


def test_bad_payment_is_rejected_without_repeating_the_input(desk):
    booking = desk.hold("1A")
    with pytest.raises(ValueError) as error:
        Payment(booking, "4111 1111 1111 1111")      # a well-known fake test number
    assert "4111" not in str(error.value)
    for args in [("BKG5001", "UPI"), (booking, 101)]:
        with pytest.raises(TypeError):
            Payment(*args)


def test_e_ticket_has_every_detail_and_lines_up():
    desk = Desk(rows=12)
    people = make_passengers([GOOD, ("Venkatasubramanian Raghunathan", 101, "Other", "9000000003")])
    booking = desk.buy("1A", "10C", people=people)
    lines = format_e_ticket(booking).split("\n")
    text = "\n".join(lines)
    for value in (booking.booking_id, booking.payment.payment_id, "(UPI)", "TN90", "Chennai → Madurai",
                  "20 Dec 2099, 21:00", "9686525475", "₹1300"):
        assert value in text
    header = next(line for line in lines if line.startswith("Ticket"))
    rows = [line for line in lines if line.startswith("TKT")]
    for row, ticket in zip(rows, booking.tickets, strict=True):
        person = ticket.passenger
        for heading, value in (("Seat", ticket.seat_label), ("Name", person.name), ("Gender", person.gender),
                               ("Status", ticket.status)):
            assert row.startswith(value, header.index(heading))
        assert row.index("₹650") == header.index("Fare")     # both 4 characters, right-aligned

    desk.system.cancel_ticket(booking.tickets[1].ticket_id)
    assert "CANCELLED" in format_e_ticket(booking)


def test_only_a_paid_booking_has_an_e_ticket(desk):
    pending, unrecorded = desk.hold("1A"), desk.hold("1B")
    unrecorded.confirm_payment()                     # skips pay(), so there is no payment to show
    for booking in (pending, unrecorded):
        with pytest.raises(ValueError):
            format_e_ticket(booking)
