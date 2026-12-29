"""Synthetic demonstration data: the single source for a fresh database."""

# customer_id, segment
CUSTOMERS = [
    (1, "Champions"),
    (2, "Loyal"),
    (3, "At Risk"),
    (4, "New Customers"),
    (5, "Champions"),
    (6, "Champions"),
    (7, "Loyal"),
    (8, "Loyal"),
    (9, "At Risk"),
    (10, "At Risk"),
    (11, "New Customers"),
    (12, "New Customers"),
]

# transaction_id, customer_id, revenue (whole GBP), transaction_date
TRANSACTIONS = [
    (1, 1, 40000, "2026-09-10"),
    (2, 2, 35000, "2026-08-15"),
    (3, 3, 30000, "2026-07-20"),
    (4, 4, 15000, "2026-10-01"),
    (5, 1, 30000, "2026-11-10"),
    (6, 5, 70000, "2026-10-05"),
    (7, 5, 29320, "2026-11-01"),
    (8, 6, 15000, "2026-09-20"),
    (9, 7, 55000, "2026-09-12"),
    (10, 7, 20000, "2026-10-12"),
    (11, 8, 20000, "2026-11-05"),
    (12, 8, 13810, "2026-11-12"),
    (13, 9, 30000, "2026-03-10"),
    (14, 9, 20000, "2026-05-15"),
    (15, 10, 11240, "2026-06-01"),
    (16, 11, 20000, "2026-10-20"),
    (17, 11, 17500, "2026-11-01"),
    (18, 12, 15000, "2026-11-10"),
]

# Control totals, written by hand rather than derived from the rows above, so
# that a typo in a row is caught by reconciliation.
# segment: (customers, transactions, revenue)
EXPECTED_SEGMENT_TOTALS = {
    "Champions": (3, 5, 184320),
    "Loyal": (3, 5, 143810),
    "At Risk": (3, 4, 91240),
    "New Customers": (3, 4, 67500),
}
