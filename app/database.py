import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .seed_data import (
    CUSTOMERS,
    EXPECTED_SEGMENT_TOTALS,
    TRANSACTIONS,
)

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"

SCHEMA = (
    """
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        segment TEXT NOT NULL
    )
    """,
    # The CHECK rejects anything except a real date in YYYY-MM-DD form.
    """
    CREATE TABLE transactions (
        transaction_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        revenue INTEGER NOT NULL CHECK (revenue >= 0),
        currency TEXT NOT NULL DEFAULT 'GBP',
        transaction_date TEXT NOT NULL
            CHECK (transaction_date IS date(transaction_date)),
        FOREIGN KEY (customer_id)
            REFERENCES customers(customer_id)
    )
    """,
)


@contextmanager
def get_connection(db_path=None):
    path = Path(db_path) if db_path is not None else DB_PATH

    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path)

    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            yield connection

    finally:
        connection.close()


def initialise_database(db_path=None):
    """
    Create and seed the demonstration database if it does not exist yet.

    Returns True if it was created and False if tables were already present.
    An existing database is never modified. Creation is one transaction: if
    the seeded data does not reconcile, nothing is saved.
    """
    with get_connection(db_path) as connection:
        if _transaction_columns(connection):
            return False

        # An explicit BEGIN makes the CREATE statements roll back too.
        connection.execute("BEGIN")

        for statement in SCHEMA:
            connection.execute(statement)

        connection.executemany(
            "INSERT INTO customers (customer_id, segment) VALUES (?, ?)",
            CUSTOMERS,
        )
        connection.executemany(
            """
            INSERT INTO transactions
                (transaction_id, customer_id, revenue, transaction_date)
            VALUES (?, ?, ?, ?)
            """,
            TRANSACTIONS,
        )

        problems = _reconcile(connection)

        if problems:
            raise RuntimeError(
                "Seed data did not reconcile: " + "; ".join(problems)
            )

    return True


def database_is_ready(db_path=None):
    """Check that the database exists with the current schema."""
    path = Path(db_path) if db_path is not None else DB_PATH

    if not path.exists():
        return False

    with get_connection(path) as connection:
        return "transaction_date" in _transaction_columns(connection)


def require_database():
    """Stop a command early, with instructions, if there is no database."""
    if not database_is_ready():
        raise SystemExit(
            "The database is missing or out of date. "
            "Run: python -m app.setup_database"
        )


def get_dataset_summary(db_path=None):
    with get_connection(db_path) as connection:
        row = connection.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM customers) AS customers,
                COUNT(*) AS transactions,
                MIN(transaction_date) AS first_date,
                MAX(transaction_date) AS last_date
            FROM transactions
            """
        ).fetchone()

    return dict(row)


def reconcile_demo_data(db_path=None):
    """Return a list of differences from the expected demonstration data."""
    with get_connection(db_path) as connection:
        return _reconcile(connection)


def _transaction_columns(connection):
    return {
        row["name"]
        for row in connection.execute("PRAGMA table_info(transactions)")
    }


def _reconcile(connection):
    problems = []

    if "transaction_date" not in _transaction_columns(connection):
        return ["transactions.transaction_date is missing"]

    if connection.execute("PRAGMA foreign_key_check").fetchall():
        problems.append("transactions refer to missing customers")

    invalid_dates = connection.execute(
        """
        SELECT COUNT(*)
        FROM transactions
        WHERE transaction_date IS NULL
            OR transaction_date IS NOT date(transaction_date)
        """
    ).fetchone()[0]

    if invalid_dates:
        problems.append(f"{invalid_dates} missing or invalid dates")

    rows = connection.execute(
        """
        SELECT
            c.segment,
            COUNT(DISTINCT c.customer_id),
            COUNT(t.transaction_id),
            COALESCE(SUM(t.revenue), 0)
        FROM customers AS c
        LEFT JOIN transactions AS t
            ON c.customer_id = t.customer_id
        GROUP BY c.segment
        """
    ).fetchall()

    actual = {row[0]: tuple(row[1:]) for row in rows}

    for segment in sorted(actual.keys() | EXPECTED_SEGMENT_TOTALS.keys()):
        expected_totals = EXPECTED_SEGMENT_TOTALS.get(segment)
        actual_totals = actual.get(segment)

        if actual_totals != expected_totals:
            problems.append(
                f"{segment}: expected {expected_totals}, "
                f"found {actual_totals}"
            )

    return problems


def get_top_revenue_segment_sql(db_path=None):
    with get_connection(db_path) as connection:
        row = connection.execute(
            """
            SELECT
                c.segment,
                SUM(t.revenue) AS revenue,
                t.currency
            FROM customers AS c
            JOIN transactions AS t
                ON c.customer_id = t.customer_id
            GROUP BY c.segment, t.currency
            ORDER BY revenue DESC, c.segment ASC
            LIMIT 1
            """
        ).fetchone()

    return dict(row) if row else None


def get_segment_revenue_sql(segment, db_path=None):
    with get_connection(db_path) as connection:
        row = connection.execute(
            """
            SELECT
                c.segment,
                SUM(t.revenue) AS revenue,
                t.currency
            FROM customers AS c
            JOIN transactions AS t
                ON c.customer_id = t.customer_id
            WHERE c.segment = ?
            GROUP BY c.segment, t.currency
            """,
            (segment,),
        ).fetchone()

    return dict(row) if row else None
