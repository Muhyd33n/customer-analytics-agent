
import json
import tempfile
import unittest
from pathlib import Path

from .execution_logger import save_execution_record
from .metrics import AgentMetrics


class TestExecutionLogger(unittest.TestCase):

    def test_creates_valid_json_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "executions.jsonl"
            metrics = AgentMetrics()

            save_execution_record(
                question="Which segment leads?",
                answer="Champions: £184,320",
                metrics=metrics,
                file_path=path,
            )

            records = path.read_text(
                encoding="utf-8"
            ).splitlines()

            self.assertEqual(len(records), 1)

            record = json.loads(records[0])

            self.assertEqual(
                record["question"],
                "Which segment leads?",
            )
            self.assertEqual(
                record["answer"],
                "Champions: £184,320",
            )
            self.assertIn("timestamp", record)
            self.assertIn("metrics", record)

    def test_appends_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "executions.jsonl"
            metrics = AgentMetrics()

            for question in ["Question 1", "Question 2"]:
                save_execution_record(
                    question=question,
                    answer="Test answer",
                    metrics=metrics,
                    file_path=path,
                )

            records = [
                json.loads(line)
                for line in path.read_text(
                    encoding="utf-8"
                ).splitlines()
            ]

            self.assertEqual(len(records), 2)
            self.assertEqual(
                [record["question"] for record in records],
                ["Question 1", "Question 2"],
            )
            
    
    def test_execution_ids_are_unique(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "executions.jsonl"
            metrics = AgentMetrics()

            first = save_execution_record(
                question="Question 1",
                answer="Answer 1",
                metrics=metrics,
                file_path=path,
            )

            second = save_execution_record(
                question="Question 2",
                answer="Answer 2",
                metrics=metrics,
                file_path=path,
            )

            self.assertIn("execution_id", first)
            self.assertNotEqual(
                first["execution_id"],
                second["execution_id"],
            )



if __name__ == "__main__":
    unittest.main()
