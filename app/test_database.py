
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import database
from .database import (
    database_is_ready,
    reconcile_demo_data,
    initialise_database,
    get_connection,
    get_top_revenue_segment_sql,
    get_segment_revenue_sql,
)


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

        initialise_database(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_top_revenue_segment(self):
        result = get_top_revenue_segment_sql(self.db_path)

        self.assertEqual(result["segment"], "Champions")
        self.assertEqual(result["revenue"], 184320)
        self.assertEqual(result["currency"], "GBP")

    def test_loyal_revenue(self):
        result = get_segment_revenue_sql(
            "Loyal",
            self.db_path,
        )

        self.assertEqual(result["revenue"], 143810)

    def test_unknown_segment(self):
        result = get_segment_revenue_sql(
            "Nonexistent",
            self.db_path,
        )

        self.assertIsNone(result)

    def test_database_initialisation_is_idempotent(self):
        initialise_database(self.db_path)
        initialise_database(self.db_path)

        with get_connection(self.db_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM transactions"
            ).fetchone()[0]

        self.assertEqual(count, 18)

    def test_revenue_aggregation(self):
        with get_connection(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO transactions
                    (transaction_id, customer_id, revenue, currency,
                     transaction_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (100, 1, 5000, "GBP", "2026-11-15"),
            )

        result = get_segment_revenue_sql(
            "Champions",
            self.db_path,
        )

        self.assertEqual(result["revenue"], 189320)

    def test_parameterised_query_rejects_injection(self):
        result = get_segment_revenue_sql(
            "Loyal' OR 1=1 --",
            self.db_path,
        )

        self.assertIsNone(result)

        with get_connection(self.db_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM customers"
            ).fetchone()[0]

        self.assertEqual(count, 12)

    def test_seed_data_reconciles(self):
        self.assertTrue(database_is_ready(self.db_path))
        self.assertEqual(reconcile_demo_data(self.db_path), [])

    def test_initialisation_does_not_restore_deleted_rows(self):
        with get_connection(self.db_path) as connection:
            connection.execute(
                "DELETE FROM transactions WHERE transaction_id = 1"
            )

        self.assertFalse(initialise_database(self.db_path))
        self.assertEqual(
            get_segment_revenue_sql("Champions", self.db_path)["revenue"],
            144320,
        )
        self.assertEqual(len(reconcile_demo_data(self.db_path)), 1)

    def test_seed_that_does_not_reconcile_is_rolled_back(self):
        path = Path(self.temp_dir.name) / "bad.db"
        bad_seed = [(1, 1, 999, "2026-11-01")]

        with patch.object(database, "TRANSACTIONS", bad_seed):
            with self.assertRaisesRegex(RuntimeError, "reconcile"):
                initialise_database(path)

        self.assertFalse(database_is_ready(path))
        self.assertTrue(initialise_database(path))

    def test_invalid_dates_are_rejected(self):
        for value in (None, "19/11/2026", "2026-02-30"):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError):
                    with get_connection(self.db_path) as connection:
                        connection.execute(
                            """
                            INSERT INTO transactions
                                (customer_id, revenue, transaction_date)
                            VALUES (1, 100, ?)
                            """,
                            (value,),
                        )

    def test_missing_and_outdated_databases_are_not_ready(self):
        path = Path(self.temp_dir.name) / "old.db"
        self.assertFalse(database_is_ready(path))
        self.assertFalse(path.exists())

        with get_connection(path) as connection:
            connection.execute(
                "CREATE TABLE transactions (transaction_id INTEGER)"
            )

        self.assertFalse(database_is_ready(path))


if __name__ == "__main__":
    unittest.main()
