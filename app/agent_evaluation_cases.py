
AGENT_EVALUATION_CASES = [
    {
        "id": "AGENT_001",
        "question": "Which customer segment generates the highest revenue?",
        "allowed_tool_sequences": [
            ["get_top_revenue_segment"],
        ],
        "expected_calls": [
            {
                "tool_name": "get_top_revenue_segment",
                "arguments": {},
            }
        ],
        "expected_answer_contains": [
            "Champions",
            "184320",
        ],
    },
    {
        "id": "AGENT_002",
        "question": "How much revenue did Loyal customers generate?",
        "allowed_tool_sequences": [
            ["get_segment_revenue"],
        ],
        "expected_calls": [
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Loyal"},
            }
        ],
        "expected_answer_contains": [
            "Loyal",
            "143810",
        ],
    },
    {
        "id": "AGENT_003",
        "question": "Compare Champions and Loyal customer revenue.",
        "allowed_tool_sequences": [
            [
                "get_segment_revenue",
                "get_segment_revenue",
            ],
        ],
        "expected_calls": [
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Champions"},
            },
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Loyal"},
            },
        ],
        "expected_answer_contains": [
            "184320",
            "143810",
            "40510",
        ],
    },
    {
        "id": "AGENT_004",
        "question": (
            "As of 2026-11-19, which customers have not purchased in "
            "the last 90 days? Give the days since each last purchase."
        ),
        "allowed_tool_sequences": [
            ["get_inactive_customers"],
        ],
        "expected_calls": [
            {
                "tool_name": "get_inactive_customers",
                "arguments": {
                    "as_of_date": "2026-11-19",
                    "inactive_days": 90,
                },
            }
        ],
        "expected_answer_contains": ["96", "122", "171", "188"],
    },
    {
        "id": "AGENT_005",
        "question": (
            "As of 2026-11-19, what are the recency, frequency and "
            "monetary values of customer 5?"
        ),
        "allowed_tool_sequences": [
            ["calculate_customer_rfm"],
        ],
        "expected_calls": [
            {
                "tool_name": "calculate_customer_rfm",
                "arguments": {"as_of_date": "2026-11-19"},
            }
        ],
        "expected_answer_contains": ["18", "99320"],
    },
]
