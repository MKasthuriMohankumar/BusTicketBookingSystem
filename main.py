import sys
from datetime import datetime, timedelta

from booking_system import (Booking, Bus, BusTicketBooking, Passenger, Payment, SeatSelection, format_e_ticket,
                            make_passengers)

# For the demo only: this is NOT real security. Anyone who can read this file can read the PIN.
# A real app would store only a salted hash of it, limit the attempts and give each admin their own login.
ADMIN_PIN = "1234"


# --- Input helpers: each one keeps asking until the answer is valid ---
# input_func is a parameter so tests can pass a fake that returns scripted answers.

def ask_text(prompt, input_func=input):
    while True:
        text = input_func(prompt).strip()
        if text:
            return text
        print("Please enter something.")


def ask_int(prompt, low, high, input_func=input):
    while True:
        try:
            number = int(input_func(prompt))     # ValueError for "abc", "2.5" and ""
        except ValueError:
            print("Please enter a whole number.")
            continue
        if low <= number <= high:
            return number
        print(f"Please enter a number from {low} to {high}.")


def ask_choice(prompt, options, input_func=input):
    # Ignores case, but returns the option as it is written in options: "upi" -> "UPI".
    options = list(options)
    while True:
        answer = input_func(prompt).strip().lower()
        for option in options:
            if answer == option.lower():
                return option
        print(f"Please enter one of: {', '.join(options)}.")


def ask_yes_no(prompt, input_func=input):
    # Returns a real bool, which is what BusTicketBooking.pay needs.
    return ask_choice(f"{prompt} (y/n): ", ("y", "n"), input_func) == "y"


def ask_checked(prompt, check, input_func=input):
    # check raises a ValueError for a bad answer. The rules stay in the classes, so there is only one copy.
    while True:
        text = input_func(prompt).strip()
        try:
            check(text)
            return text
        except ValueError as e:
            print(f"{e}.")


def ask_date(prompt, input_func=input):
    return ask_checked(prompt, Bus.parse_date, input_func)


def ask_time(prompt, input_func=input):
    return ask_checked(prompt, Bus.parse_time, input_func)


def ask_phone(prompt, input_func=input):
    return ask_checked(prompt, Passenger.check_phone, input_func)


# --- Customer flows: ask, call a BusTicketBooking method, show the result ---
# Every flow takes (system, input_func), so run_menu can call any of them the same way.

def search_flow(system, input_func=input):
    source = ask_text("From: ", input_func)
    destination = ask_text("To: ", input_func)
    date = ask_date("Date (DD-MM-YYYY): ", input_func)
    sort_by = ask_choice("Sort by (time/fare): ", system.SORT_KEYS, input_func)
    trips = system.search_trips(source, destination, date, sort_by)
    if not trips:
        print("No buses found for that route and date.")
        return

    print()
    for number, bus in enumerate(trips, start=1):
        print(f"{number}. {bus}")
    number = ask_int("Choose a bus (0 to go back): ", 0, len(trips), input_func)
    if number == 0:
        return
    bus = trips[number - 1]                  # the list counts from 1, indexes from 0
    if bus.available_seats == 0:
        offer_waiting_list(system, bus, input_func)
    else:
        book_flow(system, bus, input_func)


def offer_waiting_list(system, bus, input_func=input):
    print(f"Bus {bus.bus_number} is full.")
    if not ask_yes_no("Join the waiting list?", input_func):
        return
    [passenger] = make_passengers([ask_passenger(input_func)])
    position = system.join_waiting_list(bus.bus_number, passenger)
    print(f"You are number {position} on the waiting list.")
    print("If you get a seat, it will show in 'My bookings', waiting for payment.")


def book_flow(system, bus, input_func=input):
    # Nothing is held until book_selection, so leaving before then needs no clean-up.
    selection = pick_seats(bus, input_func)
    seats = selection.seats()
    if not seats:
        print("No seats picked, so nothing was booked.")
        return

    details = []
    for seat in seats:
        print(f"\nPassenger for seat {seat}")
        details.append(ask_passenger(input_func))
    passengers = make_passengers(details)

    print("\n--- Booking summary ---")
    print(f"Bus {bus.bus_number} | {bus.source} -> {bus.destination} | {bus.departure.strftime('%d %b %Y, %H:%M')}")
    for seat, passenger in zip(seats, passengers):
        print(f"  Seat {seat}: {passenger}")
    print(f"Total: ₹{bus.fare * len(seats)}")
    if not ask_yes_no("Book these seats?", input_func):
        print("Nothing was booked.")
        return
    booking = system.book_selection(selection, passengers)
    print(f"Seats held. Your booking ID is {booking.booking_id}.")
    pay_for(system, booking, input_func)


def pick_seats(bus, input_func=input):
    selection = SeatSelection(bus)
    print()
    bus.display_seats()
    while True:
        command = ask_text("Seat to pick (e.g. 1A), u = undo, d = done: ", input_func).lower()
        if command == "d":
            return selection
        # Caught here, not in run_menu: one bad seat must not lose the seats already picked.
        try:
            if command == "u":
                print(f"Removed {selection.undo()}.")
            else:
                selection.pick(command)
        except ValueError as e:
            print(f"Sorry: {e}")
        print(f"Picked: {', '.join(selection.seats()) or 'none'}")


def ask_passenger(input_func=input):
    # In the order make_passengers expects.
    return (ask_text("Name: ", input_func),
            ask_int("Age: ", 1, 120, input_func),
            ask_choice(f"Gender ({'/'.join(Passenger.VALID_GENDERS)}): ", Passenger.VALID_GENDERS, input_func),
            ask_phone("Phone (10 digits): ", input_func))


def pay_for(system, booking, input_func=input):
    # Simulated: only the name of the method is asked for, never card or UPI details.
    print(f"To pay: ₹{booking.total_fare}")
    method = ask_choice(f"Pay by ({'/'.join(Payment.VALID_METHODS)}): ", Payment.VALID_METHODS, input_func)
    payment = system.pay(booking.booking_id, method, ask_yes_no("Confirm payment?", input_func))
    if payment.status == Payment.SUCCESS:
        print()
        print(format_e_ticket(booking))
    else:
        print("Payment failed, seats released.")


def my_bookings_flow(system, input_func=input):
    bookings = system.my_bookings(ask_phone("Phone number: ", input_func))
    if not bookings:
        print("No bookings found for that phone number.")
    for booking in bookings:
        print(booking)
    if any(booking.status == Booking.PENDING_PAYMENT for booking in bookings):
        print("You have a booking waiting for payment: choose 'Pay for a booking' to keep the seat.")


def pay_booking_flow(system, input_func=input):
    # For someone who got a seat from the waiting list.
    booking = system.get_booking(ask_text("Booking ID: ", input_func))
    if booking.status != Booking.PENDING_PAYMENT:
        raise ValueError(f"Booking {booking.booking_id} is not waiting for payment ({booking.status})")
    print(booking)
    pay_for(system, booking, input_func)


def cancel_booking_flow(system, input_func=input):
    booking = system.get_booking(ask_text("Booking ID: ", input_func))
    if booking.status != Booking.CONFIRMED:
        raise ValueError(f"Only confirmed bookings can be cancelled; {booking.booking_id} is {booking.status}")
    print(booking)
    percent = system.current_refund_percent(booking.bus)
    if ask_yes_no(f"Cancel the whole booking? The refund is {percent}%", input_func):
        print(f"Booking cancelled. Refund: ₹{system.cancel_booking(booking.booking_id)}")


def cancel_ticket_flow(system, input_func=input):
    ticket = system.get_ticket(ask_text("Ticket ID: ", input_func))
    print(ticket)
    percent = system.current_refund_percent(ticket.bus)
    if ask_yes_no(f"Cancel this ticket? The refund is {percent}%", input_func):
        print(f"Ticket cancelled. Refund: ₹{system.cancel_ticket(ticket.ticket_id).refund}")


def leave_waiting_list_flow(system, input_func=input):
    bus_number = ask_text("Bus number: ", input_func)
    passenger = system.leave_waiting_list(bus_number, ask_phone("Phone number: ", input_func))
    print(f"{passenger.name} has left the waiting list.")


def cheapest_buses_flow(system, input_func=input):
    count = ask_int("How many buses to show (1-20): ", 1, 20, input_func)
    buses = system.cheapest_buses(count)
    if not buses:
        print("No buses available.")
    for number, bus in enumerate(buses, start=1):
        print(f"{number}. {bus}")


def plan_route_flow(system, input_func=input):
    source = ask_text("From: ", input_func)
    destination = ask_text("To: ", input_func)
    fewest = system.fewest_changes(source, destination)
    if not fewest:                           # both searches use the same graph, so neither would find one
        print("No route found, even with changes.")
        return
    cheapest, total = system.cheapest_route(source, destination)
    show_route("Fewest buses", fewest, sum(bus.fare for bus in fewest))
    show_route("Cheapest", cheapest, total)
    if len(fewest) > 1 or len(cheapest) > 1:
        print("\nArrival times aren't stored, so check that each connection is possible.")
    print("To book, use 'Search and book' for each bus.")


def show_route(title, buses, total):
    print(f"\n{title}: {len(buses)} bus(es), total ₹{total}")
    for number, bus in enumerate(buses, start=1):
        print(f"  {number}. {bus}")
    # Certain even without arrival times: a bus can't be caught if it leaves no later than the one before it.
    for first, second in zip(buses, buses[1:]):
        if second.departure <= first.departure:
            print(f"  Not possible as shown: {second.bus_number} leaves before {first.bus_number} can arrive.")


# --- Admin flows ---

def add_bus_flow(system, input_func=input):
    bus = Bus(ask_text("Bus number: ", input_func),
              ask_text("From: ", input_func),
              ask_text("To: ", input_func),
              ask_date("Date (DD-MM-YYYY): ", input_func),
              ask_time("Time (HH:MM): ", input_func),
              ask_int("Fare: ", 0, 100_000, input_func),
              ask_int("Rows: ", 1, 50, input_func),
              ask_int("Seats per row: ", 1, Bus.MAX_SEATS_PER_ROW, input_func))
    if bus.has_departed():
        raise ValueError("The departure time is in the past")
    system.add_bus(bus)
    print(f"Added: {bus}")


def view_buses_flow(system, input_func=input):
    system.view_all_buses()


def view_bus_flow(system, input_func=input):
    bus = system.get_bus(ask_text("Bus number: ", input_func))
    print(bus)
    bus.display_seats()
    print(f"Waiting list: {len(bus.waiting_list)}")
    for position, passenger in enumerate(bus.waiting_list, start=1):
        print(f"  {position}. {passenger}")


# --- Menus: option -> (label, function). A new option is one new line. ---
# search_flow, not search_flow(): the table stores the function itself, to be called later.

def customer_flow(system, input_func=input):
    run_menu("Customer", CUSTOMER_MENU, system, input_func)


def admin_flow(system, input_func=input):
    if ask_text("Admin PIN: ", input_func) != ADMIN_PIN:
        raise ValueError("Wrong PIN")
    run_menu("Admin", ADMIN_MENU, system, input_func)


CUSTOMER_MENU = {
    "1": ("Search and book", search_flow),
    "2": ("My bookings", my_bookings_flow),
    "3": ("Pay for a booking", pay_booking_flow),
    "4": ("Cancel a booking", cancel_booking_flow),
    "5": ("Cancel one ticket", cancel_ticket_flow),
    "6": ("Leave a waiting list", leave_waiting_list_flow),
    "7": ("Cheapest buses", cheapest_buses_flow),
    "8": ("Plan a route (with changes)", plan_route_flow),
}
ADMIN_MENU = {
    "1": ("Add a bus", add_bus_flow),
    "2": ("View all buses", view_buses_flow),
    "3": ("View a bus: seats and waiting list", view_bus_flow),
}
MAIN_MENU = {
    "1": ("Customer", customer_flow),
    "2": ("Admin", admin_flow),
}


def run_menu(title, menu, system, input_func=input, exit_label="Back"):
    # Works for any menu table. Returns when the user chooses 0.
    while True:
        print(f"\n=== {title} ===")
        for option, (label, _) in menu.items():
            print(f"{option}. {label}")
        print(f"0. {exit_label}")

        choice = ask_choice("Choose: ", [*menu, "0"], input_func)
        if choice == "0":
            return
        _, action = menu[choice]             # one lookup, O(1)
        # Around one action, not the whole program: an error ends that action, and the loop carries on.
        try:
            action(system, input_func)
        except (ValueError, TypeError) as e:
            print(f"Sorry: {e}")


def load_sample_data(system):
    # Dates are counted from today, so the demo buses never go out of date.
    now = datetime.now()

    def day(days):
        return (now + timedelta(days=days)).strftime(Bus.DATE_FORMAT)

    soon = now + timedelta(hours=12)         # always in the 50% refund band
    for details in [
        # TN01 to TN06 are the buses in the manual test plan: travel day is today + 2.
        ("TN01", "Chennai", "Madurai", day(2), "21:00", 650, 10, 4),
        ("TN02", "Chennai", "Madurai", day(2), "06:30", 800, 10, 4),
        ("TN03", "Chennai", "Madurai", day(2), "23:00", 650, 10, 4),     # same fare as TN01: ties sort by time
        ("TN04", "Chennai", "Coimbatore", day(2), "22:30", 750, 12, 4),
        ("TN05", "Madurai", "Chennai", day(3), "20:00", 650, 10, 4),
        ("TN06", "Salem", "Erode", day(2), "08:00", 120, 1, 2),     # two seats: easy to fill for the waiting list
        # Changing at Trichy costs 550, less than any direct bus to Madurai: fewest buses and cheapest differ.
        ("TN21", "Chennai", "Trichy", day(2), "07:00", 300, 10, 4),
        ("TN22", "Trichy", "Madurai", day(2), "16:00", 250, 10, 4),
        ("TN30", "Bengaluru", "Chennai", soon.strftime(Bus.DATE_FORMAT), soon.strftime(Bus.TIME_FORMAT), 750, 10, 4),
    ]:
        system.add_bus(Bus(*details))


def main(input_func=input):
    system = BusTicketBooking()
    load_sample_data(system)
    print("Sample buses loaded. Try one of these searches:")
    for bus in system.buses:
        print(f"  {bus.bus_number}: {bus.source} to {bus.destination} on {bus.departure.strftime(Bus.DATE_FORMAT)}")
    try:
        run_menu("Bus Ticket Booking", MAIN_MENU, system, input_func, exit_label="Exit")
    except (EOFError, KeyboardInterrupt):    # Ctrl+Z or Ctrl+C: leave politely, not with a traceback
        print()
    print("Goodbye!")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")     # a terminal that can't show ₹ prints ? instead of failing
    main()
