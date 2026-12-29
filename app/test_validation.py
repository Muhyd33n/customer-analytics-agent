
import unittest

from .validation import validate_tool_arguments


class TestToolValidation(unittest.TestCase):

    def test_valid_segment(self):
        result = validate_tool_arguments(
            "get_segment_revenue",
            {"segment": "Loyal"}
        )
        self.assertIsNone(result)

    def test_empty_segment(self):
        result = validate_tool_arguments(
            "get_segment_revenue",
            {"segment": ""}
        )
        self.assertEqual(result["error_type"], "INVALID_ARGUMENT")

    def test_numeric_segment(self):
        result = validate_tool_arguments(
            "get_segment_revenue",
            {"segment": 123}
        )
        self.assertEqual(result["error_type"], "INVALID_ARGUMENT")

    def test_missing_segment(self):
        result = validate_tool_arguments(
            "get_segment_revenue",
            {}
        )
        self.assertEqual(result["error_type"], "INVALID_ARGUMENT")

    def test_unexpected_argument(self):
        result = validate_tool_arguments(
            "get_segment_revenue",
            {"segment": "Loyal", "extra": 1}
        )
        self.assertEqual(result["error_type"], "INVALID_ARGUMENT")

    def test_top_revenue_valid(self):
        result = validate_tool_arguments(
            "get_top_revenue_segment",
            {}
        )
        self.assertIsNone(result)

    def test_top_revenue_invalid(self):
        result = validate_tool_arguments(
            "get_top_revenue_segment",
            {"segment": "Loyal"}
        )
        self.assertEqual(result["error_type"], "INVALID_ARGUMENT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
