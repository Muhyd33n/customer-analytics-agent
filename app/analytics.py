from datetime import date

from . import rfm
from .database import (
    get_top_revenue_segment_sql,
    get_segment_revenue_sql,
)
from .segment_utils import canonicalise_segment

DEFAULT_INACTIVE_DAYS = 90

# Limits how many customer records one tool call can send to the LLM.
MAX_CUSTOMER_ROWS = 50


def get_top_revenue_segment():
    result = get_top_revenue_segment_sql()

    if result is None:
        return {
            "error": "No revenue data available",
            "error_type": "NO_DATA",
        }

    return result


def get_segment_revenue(segment):
    canonical_segment = canonicalise_segment(segment)

    if canonical_segment is None:
        return {
            "error": f"Segment '{segment}' not found",
            "error_type": "SEGMENT_NOT_FOUND",
        }

    result = get_segment_revenue_sql(canonical_segment)

    if result is None:
        return {
            "error": f"Segment '{segment}' not found",
            "error_type": "SEGMENT_NOT_FOUND",
        }

    return result


def calculate_customer_rfm(as_of_date=None):
    as_of_date = as_of_date or date.today().isoformat()

    customers = sorted(
        rfm.calculate_customer_rfm(as_of_date),
        key=lambda customer: (
            -customer["monetary"],
            customer["customer_id"],
        ),
    )

    return {
        "as_of_date": as_of_date,
        **_limit_customers(customers),
    }


def get_inactive_customers(as_of_date=None, inactive_days=None):
    as_of_date = as_of_date or date.today().isoformat()

    # Not "or": zero is a valid threshold.
    if inactive_days is None:
        inactive_days = DEFAULT_INACTIVE_DAYS

    customers = sorted(
        rfm.get_inactive_customers(as_of_date, inactive_days),
        key=lambda customer: (
            -customer["recency"],
            customer["customer_id"],
        ),
    )

    return {
        "as_of_date": as_of_date,
        "inactive_days": inactive_days,
        **_limit_customers(customers),
    }


def _limit_customers(customers):
    return {
        "total_customers": len(customers),
        "truncated": len(customers) > MAX_CUSTOMER_ROWS,
        "customers": customers[:MAX_CUSTOMER_ROWS],
    }
