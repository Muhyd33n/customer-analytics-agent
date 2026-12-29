
EVALUATION_CASES = [
    {
        "id": "EVAL_001",
        "question": "Which segment generates the highest revenue?",
        "tool_name": "get_top_revenue_segment",
        "arguments": {},
        "expected": {
            "segment": "Champions",
            "revenue": 184320,
            "currency": "GBP",
        },
    },
    {
        "id": "EVAL_002",
        "question": "How much revenue did Loyal customers generate?",
        "tool_name": "get_segment_revenue",
        "arguments": {"segment": "Loyal"},
        "expected": {
            "segment": "Loyal",
            "revenue": 143810,
            "currency": "GBP",
        },
    },
    {
        "id": "EVAL_003",
        "question": "What is the revenue for VIP?",
        "tool_name": "get_segment_revenue",
        "arguments": {"segment": "VIP"},
        "expected": {
            "error_type": "SEGMENT_NOT_FOUND",
        },
    },
    {
        "id": "EVAL_004",
        "question": "What revenue did Loyal customers generate?",
        "tool_name": "get_segment_revenue",
        "arguments": {"segment": "Loyal customers"},
        "expected": {
            "segment": "Loyal",
            "revenue": 143810,
            "currency": "GBP",
        },
    },
    {
        "id": "EVAL_005",
        "question": "What happens when the segment is empty?",
        "tool_name": "get_segment_revenue",
        "arguments": {"segment": ""},
        "expected": {
            "error_type": "INVALID_ARGUMENT",
        },
    },
    {
        "id": "EVAL_006",
        "question": "Who had not purchased for 180 days on 2026-11-19?",
        "tool_name": "get_inactive_customers",
        "arguments": {
            "as_of_date": "2026-11-19",
            "inactive_days": 180,
        },
        "expected": {
            "total_customers": 1,
            "customers": [
                {
                    "customer_id": 9,
                    "segment": "At Risk",
                    "recency": 188,
                    "frequency": 2,
                    "monetary": 50000,
                    "currency": "GBP",
                },
            ],
        },
    },
    {
        "id": "EVAL_007",
        "question": "What are the RFM values on an impossible date?",
        "tool_name": "calculate_customer_rfm",
        "arguments": {"as_of_date": "2026-02-30"},
        "expected": {
            "error_type": "INVALID_ARGUMENT",
        },
    },
]
