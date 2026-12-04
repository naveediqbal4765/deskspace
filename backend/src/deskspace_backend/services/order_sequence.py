"""Order sequence allocation service for DeskSpace backend.

Provides atomic order number generation using PostgreSQL upsert with RETURNING.
Format: DS-YYYY-NNNNNN.
"""

from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.engine import Engine


def allocate_order_number(engine: Engine, year: int | None = None) -> str:
    """Atomically allocate a new order number for the given year.

    Raises:
        ValueError: If the year is outside the supported range.
        RuntimeError: If the sequence exceeds 999999.
    """
    if year is None:
        year = datetime.now(timezone.utc).year

    if not (2000 <= year <= 9999):
        raise ValueError(f"Year must be between 2000 and 9999, got {year}")

    stmt = text("""
        INSERT INTO order_sequences (year, last_value, updated_at)
        VALUES (:year, 1, now())
        ON CONFLICT (year) DO UPDATE
            SET last_value = order_sequences.last_value + 1,
                updated_at = now()
            WHERE order_sequences.last_value < 999999
        RETURNING last_value
    """)

    with engine.begin() as conn:
        result = conn.execute(stmt, {"year": year})
        last_value = result.scalar_one_or_none()

        if last_value is None:
            raise RuntimeError(
                f"Order sequence for year {year} exceeded maximum (999999)"
            )

    return f"DS-{year}-{last_value:06d}"