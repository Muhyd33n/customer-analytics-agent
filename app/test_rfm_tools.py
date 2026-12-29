import json
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from . import analytics
from .agent_config import TOOLS
from .agent_evaluator import evaluate_tool_arguments
from .demo_test_case import DemoDatabaseTestCase
from .metrics import AgentMetrics
from .orchestrator import run_agent
from .tool_executor import TOOL_REGISTRY, execute_tool


class TestRFMTools(DemoDatabaseTestCase):

    def call(self, name, **arguments):
        return execute_tool(name, json.dumps(arguments))

    def test_customer_rfm(self):
        result = self.call(
            "calculate_customer_rfm", as_of_date="2026-11-19"
        )

        self.assertEqual(result["as_of_date"], "2026-11-19")
        self.assertEqual(result["total_customers"], 12)
        self.assertFalse(result["truncated"])
        self.assertEqual(result["customers"][0], {
            "customer_id": 5,
            "segment": "Champions",
            "recency": 18,
            "frequency": 2,
            "monetary": 99320,
            "currency": "GBP",
        })

    def test_rfm_and_revenue_tools_agree(self):
        result = self.call(
            "calculate_customer_rfm", as_of_date="2026-11-19"
        )

        for segment in ("Champions", "Loyal", "At Risk", "New Customers"):
            with self.subTest(segment=segment):
                self.assertEqual(
                    sum(
                        customer["monetary"]
                        for customer in result["customers"]
                        if customer["segment"] == segment
                    ),
                    self.call("get_segment_revenue", segment=segment)[
                        "revenue"
                    ],
                )

    def test_inactive_customers(self):
        result = self.call(
            "get_inactive_customers",
            as_of_date="2026-11-19",
            inactive_days=90,
        )

        self.assertEqual(
            [
                (customer["customer_id"], customer["recency"])
                for customer in result["customers"]
            ],
            [(9, 188), (10, 171), (3, 122), (2, 96)],
        )

    def test_null_and_omitted_arguments_use_defaults(self):
        with patch.object(analytics, "date") as fake_date:
            fake_date.today.return_value = date(2026, 11, 19)

            omitted = self.call("get_inactive_customers")
            null = self.call(
                "get_inactive_customers",
                as_of_date=None,
                inactive_days=None,
            )

        self.assertEqual(omitted, null)
        self.assertEqual(omitted["as_of_date"], "2026-11-19")
        self.assertEqual(omitted["inactive_days"], 90)
        self.assertEqual(omitted["total_customers"], 4)

    def test_zero_threshold_is_not_replaced_by_default(self):
        result = self.call(
            "get_inactive_customers",
            as_of_date="2026-11-19",
            inactive_days=0,
        )

        self.assertEqual(result["inactive_days"], 0)
        self.assertEqual(result["total_customers"], 12)

    def test_large_results_are_limited(self):
        with patch.object(analytics, "MAX_CUSTOMER_ROWS", 3):
            result = self.call(
                "calculate_customer_rfm", as_of_date="2026-11-19"
            )

        self.assertEqual(len(result["customers"]), 3)
        self.assertEqual(result["total_customers"], 12)
        self.assertTrue(result["truncated"])

    def test_invalid_arguments(self):
        cases = [
            ("calculate_customer_rfm", {"as_of_date": "2026-02-30"}),
            ("calculate_customer_rfm", {"as_of_date": "20261119"}),
            ("calculate_customer_rfm", {"as_of_date": "yesterday"}),
            ("calculate_customer_rfm", {"as_of_date": ""}),
            ("calculate_customer_rfm", {"as_of_date": 20261119}),
            ("calculate_customer_rfm", {"inactive_days": 90}),
            ("get_inactive_customers", {"inactive_days": -1}),
            ("get_inactive_customers", {"inactive_days": True}),
            ("get_inactive_customers", {"inactive_days": 90.5}),
            ("get_inactive_customers", {"inactive_days": "90"}),
            ("get_inactive_customers", {"segment": "Loyal"}),
        ]

        for name, arguments in cases:
            with self.subTest(name=name, arguments=arguments):
                self.assertEqual(
                    self.call(name, **arguments).get("error_type"),
                    "INVALID_ARGUMENT",
                )

    def test_agent_receives_result_and_records_trace(self):
        arguments = {"as_of_date": "2026-11-19", "inactive_days": 180}
        tool_call = SimpleNamespace(
            type="function_call",
            name="get_inactive_customers",
            arguments=json.dumps(arguments),
            call_id="call_1",
        )
        client = Mock()
        client.responses.create.return_value = SimpleNamespace(
            id="r2", output=[], output_text="Customer 9.", usage=None
        )
        metrics = AgentMetrics()

        answer = run_agent(
            client=client,
            initial_response=SimpleNamespace(id="r1", output=[tool_call]),
            tools=TOOLS,
            instructions="Test instructions",
            metrics=metrics,
        )

        sent = client.responses.create.call_args.kwargs["input"][0]
        self.assertEqual(answer, "Customer 9.")
        self.assertEqual(
            json.loads(sent["output"])["customers"][0]["customer_id"], 9
        )
        self.assertEqual(
            metrics.summary()["tool_call_trace"],
            [{
                "tool_name": "get_inactive_customers",
                "arguments": arguments,
            }],
        )


class TestToolDefinitions(unittest.TestCase):

    def test_llm_tools_match_registry(self):
        self.assertEqual(
            sorted(tool["name"] for tool in TOOLS),
            sorted(TOOL_REGISTRY),
        )

    def test_strict_schemas_require_every_property(self):
        for tool in TOOLS:
            if tool.get("strict"):
                with self.subTest(tool=tool["name"]):
                    parameters = tool["parameters"]
                    self.assertEqual(
                        sorted(parameters["required"]),
                        sorted(parameters["properties"]),
                    )
                    self.assertFalse(parameters["additionalProperties"])

    def test_evaluator_treats_null_threshold_as_default(self):
        def call(inactive_days):
            return [{
                "tool_name": "get_inactive_customers",
                "arguments": {
                    "as_of_date": "2026-11-19",
                    "inactive_days": inactive_days,
                },
            }]

        self.assertTrue(evaluate_tool_arguments(call(None), call(90)))
        self.assertFalse(evaluate_tool_arguments(call(30), call(90)))


if __name__ == "__main__":
    unittest.main()
