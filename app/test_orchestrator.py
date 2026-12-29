
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from .demo_test_case import DemoDatabaseTestCase
from .orchestrator import run_agent
from .metrics import AgentMetrics


def make_tool_call(name, arguments, call_id):
    return SimpleNamespace(
        type="function_call",
        name=name,
        arguments=arguments,
        call_id=call_id,
    )


def make_response(response_id, output, output_text=""):
    return SimpleNamespace(
        id=response_id,
        output=output,
        output_text=output_text,
        usage= None, 
    )


class TestOrchestrator(DemoDatabaseTestCase):

    def setUp(self):
        super().setUp()
        self.client = Mock()
        self.tools = []
        self.instructions = "Use verified analytics data."

    def run_test_agent(self, initial_response):
        return run_agent(
            client=self.client,
            initial_response=initial_response,
            tools=self.tools,
            instructions=self.instructions,
        )

    def test_multiple_tools_one_round(self):
        initial = make_response("r1", [
            make_tool_call(
                "get_segment_revenue",
                '{"segment": "Champions"}',
                "call_1",
            ),
            make_tool_call(
                "get_segment_revenue",
                '{"segment": "Loyal"}',
                "call_2",
            ),
        ])

        final = make_response(
            "r2",
            [],
            "Champions generated £40,510 more.",
        )

        self.client.responses.create.return_value = final

        answer = self.run_test_agent(initial)

        self.assertIn("£40,510", answer)
        self.client.responses.create.assert_called_once()

        sent_outputs = (
            self.client.responses.create.call_args
            .kwargs["input"]
        )

        self.assertEqual(len(sent_outputs), 2)

    def test_sequential_tool_rounds(self):
        initial = make_response("r1", [
            make_tool_call(
                "get_top_revenue_segment",
                "{}",
                "call_1",
            )
        ])

        second = make_response("r2", [
            make_tool_call(
                "get_segment_revenue",
                '{"segment": "At Risk"}',
                "call_2",
            )
        ])

        final = make_response(
            "r3",
            [],
            "Champions generated £93,080 more.",
        )

        self.client.responses.create.side_effect = [
            second,
            final,
        ]

        answer = self.run_test_agent(initial)

        self.assertIn("£93,080", answer)
        self.assertEqual(
            self.client.responses.create.call_count,
            2,
        )

    def test_no_tool_calls(self):
        initial = make_response(
            "r1",
            [],
            "No tools needed.",
        )

        answer = self.run_test_agent(initial)

        self.assertEqual(answer, "No tools needed.")
        self.client.responses.create.assert_not_called()




    def test_maximum_tool_rounds(self):
            initial = make_response("r1", [
                make_tool_call(
                    "get_top_revenue_segment",
                    "{}",
                    "call_1",
                )
            ])
    
            repeated = [
                make_response(
                    f"r{i + 2}",
                    [
                        make_tool_call(
                            "get_top_revenue_segment",
                            "{}",
                            f"call_{i + 2}",
                        )
                    ],
                )
                for i in range(3)
            ]
    
            self.client.responses.create.side_effect = repeated
    
            answer = run_agent(
                client=self.client,
                initial_response=initial,
                tools=self.tools,
                instructions=self.instructions,
                max_tool_rounds=3,
            )
    
            self.assertEqual(
                answer,
                "Maximum tool rounds reached.",
            )
    
            self.assertEqual(
                self.client.responses.create.call_count,
                3,
            )
    
    
    def test_metrics_recorded_across_tool_rounds(self):
        metrics = AgentMetrics()

        initial_response = make_response(
            "response_1",
            [
                make_tool_call(
                    "get_top_revenue_segment",
                    "{}",
                    "call_1",
                )
            ],
        )

        second_response = make_response(
            "response_2",
            [
                make_tool_call(
                    "get_segment_revenue",
                    '{"segment": "Loyal"}',
                    "call_2",
                )
            ],
        )

        final_response = make_response(
            "response_3",
            [],
            "Analysis complete.",
        )

        client = Mock()
        client.responses.create.side_effect = [
            second_response,
            final_response,
        ]

        answer = run_agent(
            client=client,
            initial_response=initial_response,
            tools=[],
            instructions="Test instructions",
            metrics=metrics,
        )

        summary = metrics.summary()

        self.assertEqual(answer, "Analysis complete.")
        self.assertEqual(summary["api_calls"], 2)
        self.assertEqual(
            summary["tool_names"],
            ["get_top_revenue_segment", "get_segment_revenue"],
        )
        self.assertEqual(summary["successful_tool_calls"], 2)
        self.assertEqual(summary["failed_tool_calls"], 0)

    def test_tool_trace_across_multiple_rounds(self):
        metrics = AgentMetrics()

        initial_response = make_response(
            "response_1",
            [
                make_tool_call(
                    "get_segment_revenue",
                    '{"segment": "Champions"}',
                    "call_1",
                )
            ],
        )

        second_response = make_response(
            "response_2",
            [
                make_tool_call(
                    "get_segment_revenue",
                    '{"segment": "Loyal customers"}',
                    "call_2",
                )
            ],
        )

        final_response = make_response(
            "response_3",
            [],
            "Champions generated more revenue.",
        )

        client = Mock()
        client.responses.create.side_effect = [
            second_response,
            final_response,
        ]

        answer = run_agent(
            client=client,
            initial_response=initial_response,
            tools=[],
            instructions="Test instructions",
            metrics=metrics,
        )

        trace = metrics.summary()["tool_call_trace"]

        self.assertEqual(len(trace), 2)

        self.assertEqual(
            trace[0]["arguments"],
            {"segment": "Champions"},
        )

        self.assertEqual(
            trace[1]["arguments"],
            {"segment": "Loyal customers"},
        )

        self.assertEqual(
            metrics.summary()["tool_calls"],
            2,
        )

        self.assertEqual(
            answer,
            "Champions generated more revenue.",
        )
    
    

        summary = metrics.summary()

        
        self.assertEqual(summary["api_calls"], 2)
        self.assertEqual(summary["tool_calls"], 2)
        self.assertGreaterEqual(summary["api_latency_ms"], 0)
        self.assertGreaterEqual(summary["tool_latency_ms"], 0)
        self.assertEqual(client.responses.create.call_count, 2)

    



if __name__ == "__main__":
    unittest.main()




    