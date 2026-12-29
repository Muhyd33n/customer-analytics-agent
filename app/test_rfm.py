
import tempfile
import unittest
from pathlib import Path

from .database import get_connection
from .rfm import (
    calculate_customer_rfm,
    get_inactive_customers,
)


class TestRFM(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "rfm.db"

        with get_connection(self.db_path) as connection:
            connection.executescript("""
                CREATE TABLE customers (
                    customer_id INTEGER PRIMARY KEY,
                    segment TEXT NOT NULL
                );

                CREATE TABLE transactions (
                    transaction_id INTEGER PRIMARY KEY,
                    customer_id INTEGER NOT NULL,
                    revenue INTEGER NOT NULL,
                    transaction_date TEXT NOT NULL
                );
            """)

            connection.executemany(
                "INSERT INTO customers VALUES (?, ?)",
                [
                    (1, "Champions"),
                    (2, "At Risk"),
                    (3, "New Customers"),
                ],
            )

            connection.executemany(
                "INSERT INTO transactions VALUES (?, ?, ?, ?)",
                [
                    (1, 1, 100, "2026-11-01"),
                    (2, 1, 200, "2026-11-10"),
                    (3, 2, 500, "2026-06-01"),
                    (4, 1, 999, "2026-12-01"),
                ],
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_customer_rfm(self):
        results = calculate_customer_rfm(
            "2026-11-19",
            self.db_path,
        )

        customer = results[0]

        self.assertEqual(customer["recency"], 9)
        self.assertEqual(customer["frequency"], 2)
        self.assertEqual(customer["monetary"], 300)

    def test_inactive_customers(self):
        results = get_inactive_customers(
            "2026-11-19",
            90,
            self.db_path,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["customer_id"], 2)

    def test_future_transactions_excluded(self):
        results = calculate_customer_rfm(
            "2026-11-19",
            self.db_path,
        )

        self.assertEqual(results[0]["monetary"], 300)

    def test_customer_without_transactions(self):
        results = calculate_customer_rfm(
            "2026-11-19",
            self.db_path,
        )

        customer = results[2]

        self.assertIsNone(customer["recency"])
        self.assertEqual(customer["frequency"], 0)
        self.assertEqual(customer["monetary"], 0)

    def test_invalid_inactivity_threshold(self):
        with self.assertRaises(ValueError):
            get_inactive_customers(
                "2026-11-19",
                -10,
                self.db_path,
            )


if __name__ == "__main__":
    unittest.main()
