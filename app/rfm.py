
from datetime import date
from .database import get_connection


def calculate_customer_rfm(as_of_date, db_path=None):
    """
    Calculate RFM metrics for every customer.

    Recency: days since last transaction
    Frequency: number of transactions
    Monetary: total transaction revenue

    Only transactions on or before as_of_date
    are included.
    """
    reference_date = date.fromisoformat(as_of_date)

    with get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT
                c.customer_id,
                c.segment,
                MAX(t.transaction_date) AS last_purchase,
                COUNT(t.transaction_id) AS frequency,
                COALESCE(SUM(t.revenue), 0) AS monetary
            FROM customers AS c
            LEFT JOIN transactions AS t
                ON c.customer_id = t.customer_id
                AND t.transaction_date <= ?
            GROUP BY
                c.customer_id,
                c.segment
            ORDER BY c.customer_id
            """,
            (reference_date.isoformat(),),
        ).fetchall()

    results = []

    for row in rows:
        last_purchase = row["last_purchase"]

        recency = (
            (reference_date - date.fromisoformat(last_purchase)).days
            if last_purchase is not None
            else None
        )

        results.append({
            "customer_id": row["customer_id"],
            "segment": row["segment"],
            "recency": recency,
            "frequency": row["frequency"],
            "monetary": row["monetary"],
            "currency": "GBP",
        })

    return results


def get_inactive_customers(
    as_of_date,
    inactive_days=90,
    db_path=None,
):
    if (
        not isinstance(inactive_days, int)
        or isinstance(inactive_days, bool)
        or inactive_days < 0
    ):
        raise ValueError(
            "inactive_days must be a non-negative integer"
        )

    customers = calculate_customer_rfm(
        as_of_date,
        db_path,
    )

    return [
        customer
        for customer in customers
        if customer["recency"] is not None
        and customer["recency"] >= inactive_days
    ]
