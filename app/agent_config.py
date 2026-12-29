MODEL = "gpt-5.6"

AS_OF_DATE_PARAMETER = {
    "type": ["string", "null"],
    "description": (
        "Reference date in YYYY-MM-DD format. "
        "Use null for today unless the user gives a date."
    ),
}

TOOLS = [
    {
        "type": "function",
        "name": "get_top_revenue_segment",
        "description": (
            "Returns the customer segment with the highest "
            "revenue from the company's customer revenue data."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_segment_revenue",
        "description": (
            "Returns the revenue for a specific customer segment "
            "from the company's customer revenue data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "segment": {
                    "type": "string",
                    "description": "The customer segment name.",
                }
            },
            "required": ["segment"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "calculate_customer_rfm",
        "description": (
            "Returns recency (days since last purchase), frequency "
            "(number of transactions) and monetary value (total revenue) "
            "for individual customers, highest monetary value first. "
            "Transactions after the reference date are excluded."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "as_of_date": AS_OF_DATE_PARAMETER,
            },
            "required": ["as_of_date"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_inactive_customers",
        "description": (
            "Returns customers whose last purchase was at least a given "
            "number of days before the reference date, longest inactive "
            "first, with their RFM values. Customers who have never "
            "purchased are not included."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "as_of_date": AS_OF_DATE_PARAMETER,
                "inactive_days": {
                    "type": ["integer", "null"],
                    "description": (
                        "Minimum days since the last purchase. "
                        "Use null for the default of 90."
                    ),
                },
            },
            "required": ["as_of_date", "inactive_days"],
            "additionalProperties": False,
        },
    },
]

AGENT_INSTRUCTIONS = """
You are a customer analytics assistant.

Use the available analytics tools to answer
questions about company customer data.

You may call multiple tools in the same round
or request additional tools in subsequent rounds
when necessary.

Use only verified tool results for company-specific
facts and calculations.

If a tool returns an error, explain it accurately.
Do not invent customer segments, revenue, or currencies.

For customer-level results, state the as_of_date
the tool returned. If truncated is true, say that
only some of total_customers are shown.

Segment names are stored labels. Do not describe
them as calculated from RFM values.

If asked which customers to prioritise, base the
suggestion on tool results, explain the reasoning
and make clear that it is a suggestion.

When displaying GBP amounts, use £ or GBP,
not both.

Keep answers clear, concise, and accurate.
"""
