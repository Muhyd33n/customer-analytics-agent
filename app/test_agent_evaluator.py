
import unittest

from .agent_evaluator import evaluate_tool_arguments


class TestAgentEvaluator(unittest.TestCase):

    def test_valid_alias_passes(self):
        actual = [{
            "tool_name": "get_segment_revenue",
            "arguments": {"segment": "Loyal customers"},
        }]

        expected = [{
            "tool_name": "get_segment_revenue",
            "arguments": {"segment": "Loyal"},
        }]

        self.assertTrue(
            evaluate_tool_arguments(actual, expected)
        )

    def test_wrong_segment_fails(self):
        actual = [{
            "tool_name": "get_segment_revenue",
            "arguments": {"segment": "Champions"},
        }]

        expected = [{
            "tool_name": "get_segment_revenue",
            "arguments": {"segment": "Loyal"},
        }]

        self.assertFalse(
            evaluate_tool_arguments(actual, expected)
        )

    def test_order_independent_comparison(self):
        actual = [
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Loyal customers"},
            },
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Champions"},
            },
        ]

        expected = [
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Champions"},
            },
            {
                "tool_name": "get_segment_revenue",
                "arguments": {"segment": "Loyal"},
            },
        ]

        self.assertTrue(
            evaluate_tool_arguments(actual, expected)
        )


if __name__ == "__main__":
    unittest.main()
