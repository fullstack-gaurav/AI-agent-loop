from __future__ import annotations

from datetime import datetime
from threading import RLock

from domains.scheduling.availability import Availability
from domains.scheduling.models import Booking, Meeting
from domains.scheduling.schemas import BookingError, RepositoryError


class SchedulingRepository:
    """Thread-safe in-memory repository for local development and tests.

    Production should replace this adapter with durable database transactions.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._bookings: dict[str, Booking] = {}
        self._availability: dict[int, dict[str, Availability]] = {}

    def is_slot_available(self, panel_id: int, start_time: datetime, end_time: datetime, *, exclude_booking_id: str | None = None) -> bool:
        with self._lock:
            return self._is_slot_available(panel_id, start_time, end_time, exclude_booking_id=exclude_booking_id)

    def book(self, booking: Booking) -> Booking:
        with self._lock:
            if booking.booking_id in self._bookings:
                raise RepositoryError(f"Booking {booking.booking_id} already exists")
            if not self._is_slot_available(booking.panel_id, booking.meeting.start_time, booking.meeting.end_time):
                raise BookingError("Slot is not available")
            self._bookings[booking.booking_id] = booking
            return booking

    def fetch_booking(self, booking_id: str) -> Booking:
        with self._lock:
            try:
                return self._bookings[booking_id]
            except KeyError as error:
                raise RepositoryError(f"Booking {booking_id} was not found") from error

    def cancel_booking(self, booking_id: str) -> None:
        with self._lock:
            if booking_id not in self._bookings:
                raise RepositoryError(f"Booking {booking_id} was not found")
            del self._bookings[booking_id]

    def reschedule_booking(self, booking_id: str, meeting: Meeting) -> Booking:
        with self._lock:
            booking = self.fetch_booking(booking_id)
            if not self._is_slot_available(booking.panel_id, meeting.start_time, meeting.end_time, exclude_booking_id=booking_id):
                raise BookingError("Slot is not available")
            booking.meeting = meeting
            return booking

    def add_availability(self, availability: Availability) -> Availability:
        with self._lock:
            panel_availability = self._availability.setdefault(availability.panel_id, {})
            if any(
                availability.start_time < existing.end_time
                and availability.end_time > existing.start_time
                for existing in panel_availability.values()
            ):
                raise BookingError("Availability overlaps an existing availability range")
            panel_availability[availability.availability_id] = availability
            return availability

    def remove_availability(self, panel_id: int, availability_id: str) -> None:
        with self._lock:
            try:
                del self._availability[panel_id][availability_id]
            except KeyError as error:
                raise RepositoryError(f"Availability {availability_id} for panel {panel_id} was not found") from error

    def find_available_slots(self, panel_id: int, start_time: datetime, end_time: datetime) -> list[tuple[datetime, datetime]]:
        with self._lock:
            ranges = self._availability.get(panel_id, {}).values()
            bookings = sorted(
                (booking.meeting.start_time, booking.meeting.end_time)
                for booking in self._bookings.values()
                if booking.panel_id == panel_id
            )
            return [
                free_range
                for availability in ranges
                for free_range in self._subtract_bookings(
                    max(start_time, availability.start_time), min(end_time, availability.end_time), bookings
                )
            ]

    def _is_slot_available(self, panel_id: int, start_time: datetime, end_time: datetime, *, exclude_booking_id: str | None = None) -> bool:
        if start_time >= end_time:
            return False
        panel_availability = self._availability.get(panel_id, {}).values()
        if panel_availability and not any(
            availability.start_time <= start_time and availability.end_time >= end_time
            for availability in panel_availability
        ):
            return False
        return not any(
            booking.panel_id == panel_id
            and booking.booking_id != exclude_booking_id
            and start_time < booking.meeting.end_time
            and end_time > booking.meeting.start_time
            for booking in self._bookings.values()
        )

    @staticmethod
    def _subtract_bookings(start_time: datetime, end_time: datetime, bookings: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
        if start_time >= end_time:
            return []
        free_ranges: list[tuple[datetime, datetime]] = []
        cursor = start_time
        for booked_start, booked_end in bookings:
            if booked_end <= cursor or booked_start >= end_time:
                continue
            if cursor < booked_start:
                free_ranges.append((cursor, min(booked_start, end_time)))
            cursor = max(cursor, booked_end)
            if cursor >= end_time:
                break
        if cursor < end_time:
            free_ranges.append((cursor, end_time))
        return free_ranges
