# The menu. Run with: py main.py

import sys
from datetime import datetime, timedelta
from booking_system import BookingSystem
from data_structures import Stack
from models import Bus, Passenger, PAYMENT_METHODS, GST_RATES, format_e_ticket, parse_date

ADMIN_PIN = "1234"       # demo only: anyone who reads this file can see it, so it isn't real security


# ---------- Input helpers: each one asks again until the answer is valid ----------

def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text != "":
            return text
        print("Please enter something.")


def ask_number(prompt, low, high):
    while True:
        try:
            number = int(input(prompt))
        except ValueError:
            print("Please enter a whole number.")
            continue
        if low <= number <= high:
            return number
        print(f"Please enter a number from {low} to {high}.")


def ask_choice(prompt, choices):
    while True:
        answer = input(prompt).strip().lower()
        for choice in choices:
            if answer == choice.lower():
                return choice
        print("Please enter one of: " + ", ".join(choices))


def ask_yes_no(prompt):
    return ask_choice(prompt + " (y/n): ", ["y", "n"]) == "y"


def ask_date(prompt):
    while True:
        text = input(prompt).strip()
        try:
            parse_date(text)
            return text
        except ValueError as error:
            print(error)


def ask_passenger():
    while True:
        name = ask_text("Name: ")
        age = ask_number("Age: ", 1, 120)
        gender = ask_choice("Gender (Male/Female/Other): ", ["Male", "Female", "Other"])
        phone = ask_text("Phone (10 digits): ")
        needs_priority = False
        if age < 60:                 # 60 or older is priority anyway, so don't ask
            needs_priority = ask_yes_no("Pregnant, elderly or differently abled?")
        try:
            return Passenger(name, age, gender, phone, needs_priority)
        except ValueError as error:
            print("Sorry:", error, "- please enter the details again.")


# ---------- Customer ----------

def search_and_book(system):
    source = ask_text("From: ")
    destination = ask_text("To: ")
    date = ask_date("Date (DD-MM-YYYY): ")
    sort_by = ask_choice("Sort by (time/fare): ", ["time", "fare"])
    buses = system.search(source, destination, date, sort_by)
    if len(buses) == 0:
        print("No buses found for that route and date.")
        return

    print()
    for i in range(len(buses)):
        print(f"{i + 1}. {buses[i]}")
    choice = ask_number("Choose a bus (0 to go back): ", 0, len(buses))
    if choice == 0:
        return
    bus = buses[choice - 1]
    if bus.free_seats == 0:
        offer_waiting_list(system, bus)
        return

    seats = pick_seats(bus)
    if len(seats) == 0:
        print("No seats picked, so nothing was booked.")
        return
    passengers = []
    for seat in seats:
        print("\nPassenger for seat " + seat)
        passengers.append(ask_passenger())
    # Row 1 rule. If it fails, the menu shows the error and the customer starts the booking again.
    system.check_priority(bus, seats, passengers)

    print("\n--- Booking summary ---")
    print(bus)
    for i in range(len(seats)):
        print(f"  Seat {seats[i]}: {passengers[i]}")
    fare = bus.fare * len(seats)
    gst = round(bus.fare * GST_RATES[bus.bus_type] / 100, 2) * len(seats)   # same as each ticket's GST
    print(f"Fare : ₹{fare:.2f}")
    print(f"GST  : ₹{gst:.2f} ({GST_RATES[bus.bus_type]}%, {bus.bus_type})")
    print(f"Total: ₹{fare + gst:.2f}")
    if not ask_yes_no("Book these seats?"):
        print("Nothing was booked.")
        return
    booking = system.book(bus, seats, passengers)
    print("Seats held. Your booking ID is " + booking.id)
    pay_for(system, booking)


def pick_seats(bus):
    picks = Stack()                  # a stack, so 'u' removes the latest pick
    print()
    bus.show_seats()
    while True:
        command = ask_text("Seat to pick (e.g. 1A), u = undo, d = done: ").upper()
        if command == "D":
            return picks.items[:]
        try:
            if command == "U":
                print("Removed " + picks.pop())
            else:
                row, col = bus.seat_to_index(command)
                seat = bus.index_to_seat(row, col)
                if not bus.is_free(seat):
                    print("Sorry: seat " + seat + " is already booked")
                elif seat in picks.items:
                    print("Sorry: seat " + seat + " is already picked")
                else:
                    picks.push(seat)
        except ValueError as error:
            print("Sorry:", error)
        if picks.is_empty():
            print("Picked: none")
        else:
            print("Picked: " + ", ".join(picks.items))


def pay_for(system, booking):
    """Simulated: only the method name is asked for, never card or UPI details."""
    print(f"To pay: ₹{booking.total_fare():.2f}")
    method = ask_choice("Pay by (UPI/Card/Net Banking): ", PAYMENT_METHODS)
    confirm = ask_yes_no("Confirm payment?")
    payment = system.pay(booking.id, method, confirm)
    if payment.status == "SUCCESS":
        print()
        print(format_e_ticket(booking))
    else:
        print("Payment failed, seats released.")


def offer_waiting_list(system, bus):
    print("Bus " + bus.number + " is full.")
    if not ask_yes_no("Join the waiting list?"):
        return
    passenger = ask_passenger()
    place = system.join_waiting_list(bus, passenger)
    print(f"You are number {place} on the waiting list.")
    print("If you get a seat, it will show in 'My bookings', waiting for payment.")


def my_bookings(system):
    bookings = system.my_bookings(ask_text("Phone number: "))
    if len(bookings) == 0:
        print("No bookings found for that phone number.")
    for booking in bookings:
        print(booking)
        if booking.status == "PENDING_PAYMENT":
            print("  This booking is waiting for payment: choose 'Pay for a booking' to keep the seat.")


def pay_for_booking(system):
    booking = system.get_booking(ask_text("Booking ID: "))
    if booking.status != "PENDING_PAYMENT":
        raise ValueError("Booking " + booking.id + " is not waiting for payment")
    print(booking)
    pay_for(system, booking)


def cancel_booking(system):
    booking = system.get_booking(ask_text("Booking ID: "))
    if booking.status != "CONFIRMED":
        raise ValueError("Only confirmed bookings can be cancelled")
    print(booking)
    percent = system.refund_percent(booking.bus)
    if ask_yes_no(f"Cancel the whole booking? The refund is {percent}%"):
        refund = system.cancel_booking(booking.id)
        print(f"Booking cancelled. Refund: ₹{refund:.2f}")


def cancel_ticket(system):
    ticket = system.get_ticket(ask_text("Ticket ID: "))
    print(ticket)
    percent = system.refund_percent(ticket.bus)
    if ask_yes_no(f"Cancel this ticket? The refund is {percent}%"):
        system.cancel_ticket(ticket.id)
        print(f"Ticket cancelled. Refund: ₹{ticket.refund:.2f}")


def leave_waiting_list(system):
    bus_number = ask_text("Bus number: ")
    passenger = system.leave_waiting_list(bus_number, ask_text("Phone number: "))
    print(passenger.name + " has left the waiting list.")


def cheapest_buses(system):
    count = ask_number("How many buses to show (1-20): ", 1, 20)
    buses = system.cheapest_buses(count)
    if len(buses) == 0:
        print("No buses available.")
    for i in range(len(buses)):
        print(f"{i + 1}. {buses[i]}")


def plan_route(system):
    source = ask_text("From: ")
    destination = ask_text("To: ")
    fewest = system.fewest_changes(source, destination)
    if len(fewest) == 0:
        print("No route found, even with changes.")
        return
    print(f"\nBuses needed: {len(fewest)}")
    first_leg = fewest[0]
    direct = system.direct_buses(first_leg.source, first_leg.destination)
    print(f"Direct buses for the first leg, {first_leg.source} -> {first_leg.destination}:")
    for i in range(len(direct)):
        print(f"  {i + 1}. {direct[i]}")

    cheapest, total = system.cheapest_route(source, destination)
    fewest_total = 0
    for bus in fewest:
        fewest_total += bus.fare
    show_route("Fewest buses", fewest, fewest_total)
    show_route("Cheapest", cheapest, total)
    if len(fewest) > 1 or len(cheapest) > 1:
        print("\nArrival times aren't stored, so check that each connection is possible.")
    print("To book, use 'Search and book' for each bus.")


def show_route(title, buses, total):
    print(f"\n{title}: {len(buses)} bus(es), total ₹{total}")
    for i in range(len(buses)):
        print(f"  {i + 1}. {buses[i]}")


# ---------- Admin ----------

def add_bus(system):
    bus = Bus(ask_text("Bus number: "), ask_text("From: "), ask_text("To: "),
              ask_date("Date (DD-MM-YYYY): "), ask_text("Time (HH:MM): "),
              ask_number("Fare: ", 0, 100000), ask_number("Rows: ", 1, 50),
              ask_number("Seats per row: ", 1, 26),
              ask_choice("Bus type (AC/Non-AC): ", ["AC", "Non-AC"]))
    if bus.has_departed():
        raise ValueError("The departure time is in the past")
    system.add_bus(bus)
    print("Added:", bus)


def view_all_buses(system):
    if len(system.buses) == 0:
        print("No buses available")
    for bus in system.buses:
        print(bus)


def view_bus(system):
    bus = system.get_bus(ask_text("Bus number: "))
    print(bus)
    bus.show_seats()
    waiting = bus.waiting_list.to_list()
    print("Waiting list:", len(waiting))
    for i in range(len(waiting)):
        print(f"  {i + 1}. {waiting[i]}")


# ---------- Menus ----------

def customer_menu(system):
    while True:
        print("\n=== Customer ===")
        print("1. Search and book")
        print("2. My bookings")
        print("3. Pay for a booking")
        print("4. Cancel a booking")
        print("5. Cancel one ticket")
        print("6. Leave a waiting list")
        print("7. Cheapest buses")
        print("8. Plan a route (with changes)")
        print("0. Back")
        choice = input("Choose: ").strip()
        try:                         # an error ends only this action, not the program
            if choice == "1":
                search_and_book(system)
            elif choice == "2":
                my_bookings(system)
            elif choice == "3":
                pay_for_booking(system)
            elif choice == "4":
                cancel_booking(system)
            elif choice == "5":
                cancel_ticket(system)
            elif choice == "6":
                leave_waiting_list(system)
            elif choice == "7":
                cheapest_buses(system)
            elif choice == "8":
                plan_route(system)
            elif choice == "0":
                return
            else:
                print("Please choose one of the options.")
        except ValueError as error:
            print("Sorry:", error)


def admin_menu(system):
    if input("Admin PIN: ").strip() != ADMIN_PIN:
        print("Sorry: Wrong PIN")
        return
    while True:
        print("\n=== Admin ===")
        print("1. Add a bus")
        print("2. View all buses")
        print("3. View a bus: seats and waiting list")
        print("0. Back")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                add_bus(system)
            elif choice == "2":
                view_all_buses(system)
            elif choice == "3":
                view_bus(system)
            elif choice == "0":
                return
            else:
                print("Please choose one of the options.")
        except ValueError as error:
            print("Sorry:", error)


def load_sample_data(system):
    """Dates are counted from today, so the sample buses never go out of date."""
    day2 = (datetime.now() + timedelta(days=2)).strftime("%d-%m-%Y")
    day3 = (datetime.now() + timedelta(days=3)).strftime("%d-%m-%Y")
    soon = datetime.now() + timedelta(hours=12)       # always in the 50% refund band
    system.add_bus(Bus("TN01", "Chennai", "Madurai", day2, "21:00", 650, 10, 4, "AC"))
    system.add_bus(Bus("TN02", "Chennai", "Madurai", day2, "06:30", 800, 10, 4, "AC"))
    system.add_bus(Bus("TN03", "Chennai", "Madurai", day2, "23:00", 650, 10, 4, "Non-AC"))   # same fare as TN01
    system.add_bus(Bus("TN04", "Chennai", "Coimbatore", day2, "22:30", 750, 12, 4, "AC"))
    system.add_bus(Bus("TN05", "Madurai", "Chennai", day3, "20:00", 650, 10, 4, "Non-AC"))
    system.add_bus(Bus("TN06", "Salem", "Erode", day2, "08:00", 120, 1, 2, "Non-AC"))        # only 2 seats
    system.add_bus(Bus("TN21", "Chennai", "Trichy", day2, "07:00", 300, 10, 4, "Non-AC"))    # Chennai -> Trichy -> Madurai
    system.add_bus(Bus("TN22", "Trichy", "Madurai", day2, "16:00", 250, 10, 4, "Non-AC"))    # costs 550 in total
    system.add_bus(Bus("TN30", "Bengaluru", "Chennai", soon.strftime("%d-%m-%Y"), soon.strftime("%H:%M"), 750, 10, 4, "AC"))


def main():
    system = BookingSystem()
    load_sample_data(system)
    print("Sample buses loaded:")
    for bus in system.buses:
        print("  " + bus.number + ": " + bus.source + " to " + bus.destination
              + " on " + bus.departure.strftime("%d-%m-%Y"))
    try:
        while True:
            print("\n=== Bus Ticket Booking ===")
            print("1. Customer")
            print("2. Admin")
            print("0. Exit")
            choice = input("Choose: ").strip()
            if choice == "1":
                customer_menu(system)
            elif choice == "2":
                admin_menu(system)
            elif choice == "0":
                break
            else:
                print("Please choose one of the options.")
    except (KeyboardInterrupt, EOFError):        # Ctrl+C or end of input: leave politely
        print()
    print("Goodbye!")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")     # a terminal that can't show ₹ prints ? instead
    main()
