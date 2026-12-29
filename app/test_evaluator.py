
import unittest

from .demo_test_case import DemoDatabaseTestCase
from .evaluator import evaluate_case, run_evaluation


class TestEvaluator(DemoDatabaseTestCase):

    def test_correct_result_passes(self):
        case = {
            "id": "TEST_001",
            "question": "Top segment?",
            "tool_name": "get_top_revenue_segment",
            "arguments": {},
            "expected": {
                "segment": "Champions",
                "revenue": 184320,
            },
        }

        result = evaluate_case(case)

        self.assertTrue(result["passed"])

    def test_incorrect_result_fails(self):
        case = {
            "id": "TEST_002",
            "question": "Top segment?",
            "tool_name": "get_top_revenue_segment",
            "arguments": {},
            "expected": {
                "segment": "Loyal",
            },
        }

        result = evaluate_case(case)

        self.assertFalse(result["passed"])

    def test_evaluation_summary(self):
        report = run_evaluation()

        self.assertEqual(report["total_cases"], 7)
        self.assertEqual(report["passed"], 7)
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["pass_rate"], 100.0)


if __name__ == "__main__":
    unittest.main()
