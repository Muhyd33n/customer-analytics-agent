
import unittest

from .demo_test_case import DemoDatabaseTestCase
from .tool_executor import execute_tool


class TestToolExecutor(DemoDatabaseTestCase):

    def test_valid_top_segment(self):
        result = execute_tool(
            "get_top_revenue_segment",
            "{}"
        )
        self.assertEqual(result["segment"], "Champions")
        self.assertEqual(result["revenue"], 184320)

    def test_valid_segment_revenue(self):
        result = execute_tool(
            "get_segment_revenue",
            '{"segment": "Loyal"}'
        )
        self.assertEqual(result["revenue"], 143810)

    def test_segment_alias(self):
        result = execute_tool(
            "get_segment_revenue",
            '{"segment": "Loyal customers"}'
        )
        self.assertEqual(result["segment"], "Loyal")

    def test_unknown_tool(self):
        result = execute_tool(
            "unknown_tool",
            "{}"
        )
        self.assertEqual(
            result["error_type"],
            "UNKNOWN_TOOL"
        )

    def test_invalid_json(self):
        result = execute_tool(
            "get_segment_revenue",
            '{"segment":'
        )
        self.assertEqual(
            result["error_type"],
            "INVALID_ARGUMENT"
        )

    def test_missing_segment(self):
        result = execute_tool(
            "get_segment_revenue",
            "{}"
        )
        self.assertEqual(
            result["error_type"],
            "INVALID_ARGUMENT"
        )

    def test_nonexistent_segment(self):
        result = execute_tool(
            "get_segment_revenue",
            '{"segment": "VIP"}'
        )
        self.assertEqual(
            result["error_type"],
            "SEGMENT_NOT_FOUND"
        )


if __name__ == "__main__":
    unittest.main()
