import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import openai
from fastapi.testclient import TestClient

from . import web
from .demo_test_case import DemoDatabaseTestCase


def make_response(response_id, output=(), text=""):
    return SimpleNamespace(
        id=response_id, output=list(output), output_text=text, usage=None
    )


def make_tool_call(name, **arguments):
    return SimpleNamespace(
        type="function_call",
        name=name,
        arguments=json.dumps(arguments),
        call_id="call_1",
    )


class TestWeb(DemoDatabaseTestCase):

    def setUp(self):
        super().setUp()

        self.openai = Mock()
        self.create = self.openai.responses.create
        web.app.dependency_overrides[web.get_client] = lambda: self.openai
        self.addCleanup(web.app.dependency_overrides.clear)

        patcher = patch.object(web, "save_execution_record")
        self.save_record = patcher.start()
        self.addCleanup(patcher.stop)

        self.http = TestClient(web.app)

    def ask(self, question="Loyal revenue?", **extra):
        return self.http.post(
            "/api/ask", json={"question": question, **extra}
        )

    def test_answer_includes_its_evidence(self):
        self.create.side_effect = [
            make_response(
                "r1",
                [make_tool_call("get_segment_revenue", segment="Loyal")],
            ),
            make_response("r2", text="Loyal generated £143,810."),
        ]

        response = self.ask()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "answer": "Loyal generated £143,810.",
            "response_id": "r2",
            "evidence": [{
                "tool_name": "get_segment_revenue",
                "result": {
                    "segment": "Loyal",
                    "revenue": 143810,
                    "currency": "GBP",
                },
            }],
        })
        self.save_record.assert_called_once()

    def test_customer_records_are_not_in_the_logged_summary(self):
        self.create.side_effect = [
            make_response("r1", [make_tool_call("get_inactive_customers")]),
            make_response("r2", text="Done."),
        ]

        self.ask()

        metrics = self.save_record.call_args.args[2]
        self.assertEqual(len(metrics.tool_results), 1)
        self.assertNotIn("tool_results", metrics.summary())
        json.dumps(metrics.summary())

    def test_follow_up_continues_the_conversation(self):
        self.create.return_value = make_response("r3", text="Yes.")

        self.ask("And Champions?", previous_response_id="r2")

        self.assertEqual(
            self.create.call_args.kwargs["previous_response_id"], "r2"
        )

    def test_first_question_starts_a_new_conversation(self):
        self.create.return_value = make_response("r1", text="Yes.")

        self.ask()

        self.assertNotIn(
            "previous_response_id", self.create.call_args.kwargs
        )

    def test_invalid_questions_do_not_reach_openai(self):
        for question in ("", "   ", "x" * 501, None):
            with self.subTest(question=question):
                self.assertEqual(self.ask(question).status_code, 422)

        self.create.assert_not_called()

    def test_missing_key_is_explained(self):
        web.app.dependency_overrides.clear()

        with (
            patch.object(web, "load_dotenv"),
            patch.dict("os.environ", {"OPENAI_API_KEY": ""}),
        ):
            response = self.ask()

        self.assertEqual(response.status_code, 503)
        self.assertIn(".env", response.json()["detail"])

    def test_openai_errors_do_not_leak_details(self):
        self.create.side_effect = openai.OpenAIError("secret detail")

        with self.assertLogs(web.logger, "ERROR"):
            response = self.ask()

        self.assertEqual(response.status_code, 502)
        self.assertNotIn("secret", response.text)

    def test_unfinished_agent_run_is_an_error(self):
        self.create.return_value = make_response(
            "r1", [make_tool_call("get_top_revenue_segment")]
        )

        response = self.ask()

        self.assertEqual(response.status_code, 502)
        self.assertIn("narrower", response.json()["detail"])

    def test_answer_survives_a_logging_failure(self):
        self.create.return_value = make_response("r1", text="Yes.")
        self.save_record.side_effect = OSError("disk full")

        with self.assertLogs(web.logger, "ERROR"):
            self.assertEqual(self.ask().status_code, 200)

    def test_page_and_dataset_load(self):
        self.assertIn("Your question", self.http.get("/").text)
        self.assertEqual(
            self.http.get("/static/app.js").status_code, 200
        )
        self.assertEqual(self.http.get("/api/dataset").json(), {
            "customers": 12,
            "transactions": 18,
            "first_date": "2026-03-10",
            "last_date": "2026-11-12",
        })


if __name__ == "__main__":
    unittest.main()
