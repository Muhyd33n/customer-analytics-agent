
import json

from .analytics import (
    calculate_customer_rfm,
    get_inactive_customers,
    get_top_revenue_segment,
    get_segment_revenue,
)
from .validation import validate_tool_arguments


TOOL_REGISTRY = {
    "get_top_revenue_segment": get_top_revenue_segment,
    "get_segment_revenue": get_segment_revenue,
    "calculate_customer_rfm": calculate_customer_rfm,
    "get_inactive_customers": get_inactive_customers,
}


def execute_tool(tool_name, raw_arguments):
    if tool_name not in TOOL_REGISTRY:
        return {
            "error": "Unknown analytics tool.",
            "error_type": "UNKNOWN_TOOL",
        }

    try:
        arguments = json.loads(raw_arguments)
    except (json.JSONDecodeError, TypeError):
        return {
            "error": "Tool arguments must be valid JSON.",
            "error_type": "INVALID_ARGUMENT",
        }

    validation_error = validate_tool_arguments(
        tool_name,
        arguments,
    )

    if validation_error is not None:
        return validation_error

    try:
        function = TOOL_REGISTRY[tool_name]
        return function(**arguments)
    except Exception:
        return {
            "error": "The analytics function could not be executed.",
            "error_type": "EXECUTION_ERROR",
        }
