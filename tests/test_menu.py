import pytest

import main
from conftest import Desk, leaves_in, make_bus
from main import ADMIN_MENU, ADMIN_PIN, CUSTOMER_MENU, MAIN_MENU, load_sample_data, run_menu
from booking_system import BusTicketBooking

ASHA = ["Asha", "18", "female", "9686525475"]
HARI = ["Hari", "30", "Male", "9123456780"]
RAVI = ["Ravi", "40", "Male", "9000000001"]
SEARCH = ["1", "chennai", "MADURAI", "20-12-2099", "time"]


@pytest.fixture
def run(capsys):
    def run(function, *args, answers):
        # Calls function with scripted answers, and checks that every answer was used.
        script = iter(answers)
        result = function(*args, input_func=lambda prompt: next(script))
        assert list(script) == []
        return result, capsys.readouterr().out
    return run


@pytest.fixture
def customer(run):
    def customer(system, *answers):
        return run(run_menu, "Customer", CUSTOMER_MENU, system, answers=[*answers, "0"])[1]
    return customer


@pytest.fixture
def sample():
    system = BusTicketBooking()
    load_sample_data(system)
    return system


# --- Input helpers ---

@pytest.mark.parametrize("helper, args, answers, expected", [
    (main.ask_text, (), ["", "   ", " Asha "], "Asha"),
    (main.ask_int, (1, 5), ["abc", "2.5", "", "0", "6", " 5 "], 5),
    (main.ask_choice, (["UPI", "Net Banking"],), ["cash", "", " net banking "], "Net Banking"),
    (main.ask_yes_no, (), ["maybe", "yes", "Y"], True),
    (main.ask_yes_no, (), ["", "n"], False),
    (main.ask_date, (), ["31-02-2099", "2099-12-20", "", " 20-12-2099 "], "20-12-2099"),
    (main.ask_time, (), ["25:00", "9pm", "21:30"], "21:30"),
    (main.ask_phone, (), ["123", "98abc65475", " 9686525475 "], "9686525475"),
])
def test_helpers_ask_again_until_the_answer_is_valid(run, helper, args, answers, expected):
    result, printed = run(helper, "?", *args, answers=answers)
    assert result == expected
    assert len(printed.splitlines()) == len(answers) - 1     # one message per bad answer


# --- Menus ---

def test_menu_is_built_from_its_table_and_survives_errors(run):
    calls = []

    def breaks_a_rule(system, input_func):
        raise ValueError("Seat 1A is already booked")

    menu = {"1": ("Works", lambda system, input_func: calls.append("works")), "2": ("Breaks", breaks_a_rule)}
    _, printed = run(run_menu, "Test", menu, None, answers=["9", "2", "1", "0"])
    assert printed.startswith("\n=== Test ===\n1. Works\n2. Breaks\n0. Back\n")
    assert "Please enter one of: 1, 2, 0." in printed and "Sorry: Seat 1A is already booked" in printed
    assert calls == ["works"]


def test_menu_options_have_not_moved():
    assert [label for label, _ in CUSTOMER_MENU.values()] == [
        "Search and book", "My bookings", "Pay for a booking", "Cancel a booking", "Cancel one ticket",
        "Leave a waiting list", "Cheapest buses", "Plan a route (with changes)"]
    assert (list(CUSTOMER_MENU), list(ADMIN_MENU), list(MAIN_MENU)) == (list("12345678"), list("123"), list("12"))


# --- Customer ---

def test_a_customer_from_search_to_cancellation(customer):
    desk = Desk(rows=1, seats_per_row=3)
    system, bus = desk.system, desk.bus

    printed = customer(system, *SEARCH, "5", "1",                           # there is no bus number 5
                       "u", "1a", "1A", "9Z", "1b", "1c", "u", "d",         # bad picks, then undo 1C
                       *ASHA, "Hari", "abc", "200", "30", "Male", "123", "9123456780", "y", "cash", "upi", "y")
    [booking] = system.my_bookings("9686525475")
    assert booking.status == "CONFIRMED"
    assert [(t.seat_label, t.passenger.name) for t in booking.tickets] == [("1A", "Asha"), ("1B", "Hari")]
    assert main.format_e_ticket(booking) in printed
    assert "Sorry: Seat 1A is already picked\nPicked: 1A\n" in printed      # earlier picks are kept

    assert "Payment failed, seats released." in customer(system, *SEARCH, "1", "1C", "d", *HARI, "y", "Card", "n")
    assert "Nothing was booked." in customer(system, *SEARCH, "1", "1C", "d", *HARI, "n")
    assert "nothing was booked" in customer(system, *SEARCH, "1", "d")
    assert (bus.available_seats, len(system.bookings)) == (1, 2)

    desk.hold("1C")                                                         # the bus is now full
    assert "You are number 1 on the waiting list." in customer(system, *SEARCH, "1", "y", *RAVI)
    assert "Refund: ₹650" in customer(system, "5", booking.tickets[1].ticket_id.lower(), "y")
    assert "waiting for payment" in customer(system, "2", "9000000001")
    [offered] = system.my_bookings("9000000001")
    customer(system, "3", offered.booking_id, "UPI", "y")
    assert offered.status == "CONFIRMED"
    assert "is not waiting for payment" in customer(system, "3", offered.booking_id)

    customer(system, "4", booking.booking_id, "n")
    assert booking.status == "CONFIRMED"
    assert "Booking cancelled. Refund: ₹650" in customer(system, "4", booking.booking_id, "y")
    assert customer(system, "4", "XYZ", "5", "XYZ").count("not found") == 2


def test_leaving_the_waiting_list_and_a_departed_bus(customer):
    desk = Desk(rows=1, seats_per_row=1)
    desk.hold("1A")
    customer(desk.system, *SEARCH, "1", "y", *HARI)
    assert "Hari has left" in customer(desk.system, "6", "tn90", "9123456780")
    leaves_in(desk.bus, -1)
    assert "No buses found" in customer(desk.system, *SEARCH)


def test_cheapest_buses_option(customer, sample):
    printed = customer(sample, "7", "0", "abc", "3")
    assert [line.split(" | ")[0] for line in printed.splitlines() if " | " in line] == [
        "1. Bus TN06", "2. Bus TN22", "3. Bus TN21"]
    assert "No buses available." in customer(BusTicketBooking(), "7", "3")


def test_plan_a_route_option(customer, sample):
    printed = customer(sample, "8", " chennai ", "MADURAI")
    assert "Fewest buses: 1 bus(es), total ₹650\n  1. Bus TN01" in printed
    assert "Cheapest: 2 bus(es), total ₹550\n  1. Bus TN21" in printed
    assert "Arrival times aren't stored" in printed and "Not possible" not in printed
    assert "Not possible as shown: TN21 leaves before TN05 can arrive." in customer(sample, "8", "Madurai", "Trichy")
    assert "Arrival times" not in customer(sample, "8", "Salem", "Erode")    # one bus: nothing to connect
    assert "No route found" in customer(sample, "8", "Chennai", "Erode")


# --- Admin and start-up ---

def test_sample_data(sample):
    assert (len(sample.buses), any(bus.has_departed() for bus in sample.buses)) == (9, False)
    assert sample.current_refund_percent(sample.get_bus("TN30")) == 50


def test_admin(run):
    system = BusTicketBooking()
    system.add_bus(make_bus("TN01"))

    def add(number, date="20-12-2099", seats=("2",)):
        return ["1", number, "Mysuru", "Hosur", date, "10:00", "300", "2", *seats]

    _, printed = run(run_menu, "Main", MAIN_MENU, system, answers=[
        "2", "0000", "2", ADMIN_PIN, *add("KA01", seats=("27", "2")), *add("ka01"), *add("KA02", date="01-01-2020"),
        "2", "3", "ka01", "3", "nope", "0", "0"])
    for message in ("Sorry: Wrong PIN", "Added: Bus KA01", "Sorry: Bus KA01 already exists",
                    "Sorry: The departure time is in the past", "Waiting list: 0", "Sorry: Bus NOPE not found"):
        assert message in printed
    assert len(system.buses) == 2


@pytest.mark.parametrize("error", [KeyboardInterrupt, EOFError])
@pytest.mark.parametrize("answers", [[], ["1", "1", "Chennai"]])
def test_ctrl_c_and_end_of_input_exit_politely(capsys, error, answers):
    script = iter(answers)

    def fake_input(prompt):
        for answer in script:
            return answer
        raise error

    main.main(fake_input)
    assert capsys.readouterr().out.endswith("\nGoodbye!\n")
