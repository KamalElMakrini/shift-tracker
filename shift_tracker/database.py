"""Database layer owning the SQLite connection and all SQL queries."""

from datetime import date
from shift_tracker.models import (
    Employer,
    EmployerNotFoundError,
    Shift,
    ShiftNotFoundError,
    validate_shift_input,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS employer (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    hourly_rate REAL NOT NULL CHECK (hourly_rate > 0)
);

CREATE TABLE IF NOT EXISTS shift (
    id INTEGER PRIMARY KEY,
    employer_id INTEGER NOT NULL REFERENCES employer (id),
    shift_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL
);
"""


class ShiftTracker:
    """Owns a SQLite connection to store employers and shifts."""

    def __init__(self, connection):
        self._connection = connection
        # SQLite disables foreign key checks by default unless enabled per connection
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(SCHEMA)

    def add_employer(self, name: str, hourly_rate: float) -> Employer:
        """Insert a new employer and return it with its generated id."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Employer name cannot be empty.")
        with self._connection:
            cursor = self._connection.execute(
                "INSERT INTO employer (name, hourly_rate) VALUES (?, ?)",
                (clean_name, hourly_rate),
            )
        return Employer(cursor.lastrowid, clean_name, hourly_rate)

    def get_employer(self, employer_id: int) -> Employer:
        """Return the employer with this id, or raise EmployerNotFoundError."""
        row = self._connection.execute(
            "SELECT id, name, hourly_rate FROM employer WHERE id = ?",
            (employer_id,),
        ).fetchone()
        if row is None:
            raise EmployerNotFoundError(f"There is no employer with id {employer_id}.")
        return Employer(*row)

    def all_employers(self) -> list[Employer]:
        """Return all employers sorted alphabetically by name."""
        rows = self._connection.execute(
            "SELECT id, name, hourly_rate FROM employer ORDER BY name"
        ).fetchall()
        return [Employer(*row) for row in rows]

    def add_shift(
        self, employer_id: int, shift_date: str, start_time: str, end_time: str
    ) -> Shift:
        """Log a shift for an existing employer and return the created Shift."""
        self.get_employer(employer_id)
        validate_shift_input(shift_date, start_time, end_time)
        with self._connection:
            cursor = self._connection.execute(
                """
                INSERT INTO shift (employer_id, shift_date, start_time, end_time)
                VALUES (?, ?, ?, ?)
                """,
                (employer_id, shift_date, start_time, end_time),
            )
        return Shift(cursor.lastrowid, employer_id, shift_date, start_time, end_time)

    def get_shift(self, shift_id: int) -> Shift:
        """Return the shift with this id, or raise ShiftNotFoundError."""
        row = self._connection.execute(
            """
            SELECT id, employer_id, shift_date, start_time, end_time
            FROM shift
            WHERE id = ?
            """,
            (shift_id,),
        ).fetchone()
        if row is None:
            raise ShiftNotFoundError(f"There is no shift with id {shift_id}.")
        return Shift(*row)

    def update_shift(
        self, shift_id: int, shift_date: str, start_time: str, end_time: str
    ) -> Shift:
        """Update the date and times of an existing shift."""
        validate_shift_input(shift_date, start_time, end_time)
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE shift
                SET shift_date = ?, start_time = ?, end_time = ?
                WHERE id = ?
                """,
                (shift_date, start_time, end_time, shift_id),
            )
            if cursor.rowcount == 0:
                raise ShiftNotFoundError(f"There is no shift with id {shift_id}.")
        return self.get_shift(shift_id)

    def all_shifts(self) -> list[tuple[Shift, Employer]]:
        """Return all shifts paired with their employer, newest first."""
        rows = self._connection.execute(
            """
            SELECT shift.id, shift.employer_id, shift.shift_date,
                   shift.start_time, shift.end_time,
                   employer.id, employer.name, employer.hourly_rate
            FROM shift
            JOIN employer ON shift.employer_id = employer.id
            ORDER BY shift.shift_date DESC, shift.start_time DESC
            """
        ).fetchall()
        return [(Shift(*row[:5]), Employer(*row[5:])) for row in rows]

    def shifts_in_month(self, year: int, month: int) -> list[tuple[Shift, Employer]]:
        """Return all (Shift, Employer) pairs within a given year and month."""
        start = date(year, month, 1).isoformat()
        if month == 12:
            end = date(year + 1, 1, 1).isoformat()
        else:
            end = date(year, month + 1, 1).isoformat()

        # Half-open interval [start, end) works cleanly on ISO YYYY-MM-DD text dates
        rows = self._connection.execute(
            """
            SELECT shift.id, shift.employer_id, shift.shift_date,
                   shift.start_time, shift.end_time,
                   employer.id, employer.name, employer.hourly_rate
            FROM shift
            JOIN employer ON shift.employer_id = employer.id
            WHERE shift.shift_date >= ? AND shift.shift_date < ?
            ORDER BY shift.shift_date, shift.start_time
            """,
            (start, end),
        ).fetchall()
        return [(Shift(*row[:5]), Employer(*row[5:])) for row in rows]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._connection.close()