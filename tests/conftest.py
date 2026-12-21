"""Shared setup for the tests. Run them all with: py -m pytest"""
from datetime import datetime, timedelta

import pytest

from booking_system import BusTicketBooking
from models import Bus, Passenger, SeatSelection

ASHA = Passenger("Asha", 18, "Female", "9686525475")
HARI = Passenger("Hari", 30, "Male", "9123456780")
RAVI = Passenger("Ravi", 40, "Male", "9000000001")


def make_bus(number="TN90", source="Chennai", destination="Madurai", date="20-12-2099", time="21:00", fare=650,
             rows=3, seats_per_row=4):
    return Bus(number, source, destination, date, time, fare, rows, seats_per_row)


def leaves_in(bus, hours):
    bus.departure = datetime.now() + timedelta(hours=hours)


def numbers(buses):
    return [bus.bus_number for bus in buses]


class Desk:
    """A system with one bus, and short ways to book on it."""

    def __init__(self, **bus_details):
        self.system = BusTicketBooking()
        self.bus = make_bus(**bus_details)
        self.system.add_bus(self.bus)

    def select(self, *labels):
        selection = SeatSelection(self.bus)
        for label in labels:
            selection.pick(label)
        return selection

    def hold(self, *labels, people=(ASHA, HARI, RAVI)):
        # Leaves a booking waiting for payment.
        return self.system.book_selection(self.select(*labels), people[:len(labels)])

    def buy(self, *labels, people=(ASHA, HARI, RAVI)):
        booking = self.hold(*labels, people=people)
        self.system.pay(booking.booking_id, "UPI", True)
        return booking


@pytest.fixture
def desk():
    return Desk()
