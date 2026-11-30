"""Data models, validation helpers, and custom exceptions for the shift tracker."""

from dataclasses import dataclass
from datetime import date, datetime


class EmployerNotFoundError(Exception):
    """Raised when an employer id does not exist in the database."""


class ShiftNotFoundError(Exception):
    """Raised when a shift id does not exist in the database."""


def validate_shift_input(shift_date: str, start_time: str, end_time: str) -> None:
    """Validate ISO date (YYYY-MM-DD) and 24h times (HH:MM)."""
    date.fromisoformat(shift_date)
    datetime.strptime(start_time, "%H:%M")
    datetime.strptime(end_time, "%H:%M")
    if start_time == end_time:
        raise ValueError("Start time and end time cannot be identical.")


@dataclass
class Employer:
    """Represents an employer with an hourly wage."""

    id: int
    name: str
    hourly_rate: float


@dataclass
class Shift:
    """Represents a single worked shift linked to an employer."""

    id: int
    employer_id: int
    shift_date: str
    start_time: str
    end_time: str

    @property
    def duration_hours(self) -> float:
        """Calculate worked hours, supporting shifts that cross midnight."""
        start = datetime.strptime(self.start_time, "%H:%M")
        end = datetime.strptime(self.end_time, "%H:%M")
        minutes = (end - start).total_seconds() / 60
        if minutes <= 0:
            # Handle evening shifts ending after 00:00
            minutes += 24 * 60
        return minutes / 60
