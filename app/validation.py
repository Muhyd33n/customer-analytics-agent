import re
from datetime import date


def _invalid(message):
    return {
        "error": message,
        "error_type": "INVALID_ARGUMENT",
    }


def _is_iso_date(value):
    # date.fromisoformat() alone also accepts forms such as 20261119.
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
    ):
        return False

    try:
        date.fromisoformat(value)
    except ValueError:
        return False

    return True


def _validate_rfm_arguments(arguments, allowed):
    """None means "use the default", as does leaving the argument out."""
    if not set(arguments) <= allowed:
        return _invalid("Unexpected arguments for this tool.")

    as_of_date = arguments.get("as_of_date")

    if as_of_date is not None and not _is_iso_date(as_of_date):
        return _invalid(
            "as_of_date must be a valid date in YYYY-MM-DD format."
        )

    inactive_days = arguments.get("inactive_days")

    if inactive_days is not None and (
        not isinstance(inactive_days, int)
        or isinstance(inactive_days, bool)
        or inactive_days < 0
    ):
        return _invalid("inactive_days must be a non-negative integer.")

    return None


def validate_tool_arguments(tool_name, arguments):
    if not isinstance(arguments, dict):
        return {
            "error": "Tool arguments must be a dictionary.",
            "error_type": "INVALID_ARGUMENT"
        }

    if tool_name == "get_segment_revenue":
        segment = arguments.get("segment")

        if not isinstance(segment, str) or not segment.strip():
            return {
                "error": "A non-empty customer segment name is required.",
                "error_type": "INVALID_ARGUMENT"
            }

        if set(arguments) != {"segment"}:
            return {
                "error": "Unexpected arguments for segment revenue.",
                "error_type": "INVALID_ARGUMENT"
            }

    elif tool_name == "get_top_revenue_segment":
        if arguments:
            return {
                "error": "This tool does not accept arguments.",
                "error_type": "INVALID_ARGUMENT"
            }

    elif tool_name == "calculate_customer_rfm":
        return _validate_rfm_arguments(arguments, {"as_of_date"})

    elif tool_name == "get_inactive_customers":
        return _validate_rfm_arguments(
            arguments,
            {"as_of_date", "inactive_days"},
        )

    return None
