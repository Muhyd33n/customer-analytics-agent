
import unittest
from types import SimpleNamespace

from .metrics import AgentMetrics


class TestAgentMetrics(unittest.TestCase):

    def test_metrics_aggregation(self):
        metrics = AgentMetrics()

        first_response = SimpleNamespace(
            usage=SimpleNamespace(
                input_tokens=199,
                output_tokens=71,
                total_tokens=270,
            )
        )

        second_response = SimpleNamespace(
            usage=SimpleNamespace(
                input_tokens=336,
                output_tokens=104,
                total_tokens=440,
            )
        )

        metrics.record_api_response(first_response, 3919.65)
        metrics.record_api_response(second_response, 3910.19)

        metrics.record_tool_call(0.02)
        metrics.record_tool_call(0.01)

        summary = metrics.summary()

        self.assertEqual(summary["api_calls"], 2)
        self.assertEqual(summary["tool_calls"], 2)
        self.assertEqual(summary["input_tokens"], 535)
        self.assertEqual(summary["output_tokens"], 175)
        self.assertEqual(summary["total_tokens"], 710)
        self.assertAlmostEqual(
            summary["api_latency_ms"],
            7829.84,
            places=2,
        )
        self.assertAlmostEqual(
            summary["tool_latency_ms"],
            0.03,
            places=2,
        )
        
        
        
    
    def test_tool_names_are_recorded(self):
        metrics = AgentMetrics()

        metrics.record_tool_call(
            0.05,
            tool_name="get_segment_revenue",
        )

        metrics.record_tool_call(
            0.03,
            tool_name="get_top_revenue_segment",
        )

        summary = metrics.summary()

        self.assertEqual(summary["tool_calls"], 2)

        self.assertEqual(
            summary["tool_names"],
            [
                "get_segment_revenue",
                "get_top_revenue_segment",
            ],
        )
        
    
    def test_successful_and_failed_tool_calls(self):
        metrics = AgentMetrics()

        metrics.record_tool_call(
            0.05,
            tool_name="get_segment_revenue",
            success=True,
        )

        metrics.record_tool_call(
            0.03,
            tool_name="get_segment_revenue",
            success=False,
        )

        summary = metrics.summary()

        self.assertEqual(summary["tool_calls"], 2)
        self.assertEqual(
            summary["successful_tool_calls"], 1
        )
        self.assertEqual(
            summary["failed_tool_calls"], 1
        )


    def test_tool_error_types_are_recorded(self):
        metrics = AgentMetrics()

        metrics.record_tool_call(
            0.04,
            tool_name="get_segment_revenue",
            success=False,
            error_type="SEGMENT_NOT_FOUND",
        )

        summary = metrics.summary()

        self.assertEqual(summary["tool_calls"], 1)
        self.assertEqual(summary["failed_tool_calls"], 1)

        self.assertEqual(
            summary["tool_errors"],
            [
                {
                    "tool_name": "get_segment_revenue",
                    "error_type": "SEGMENT_NOT_FOUND",
                }
            ],
        )



if __name__ == "__main__":
    unittest.main()
