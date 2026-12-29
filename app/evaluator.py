
import json
from datetime import datetime, timezone
from pathlib import Path

from .database import require_database
from .evaluation_cases import EVALUATION_CASES
from .tool_executor import execute_tool


def evaluate_case(case):
    actual = execute_tool(
        case["tool_name"],
        json.dumps(case["arguments"]),
    )

    expected = case["expected"]

    passed = (
        isinstance(actual, dict)
        and all(
            actual.get(key) == value
            for key, value in expected.items()
        )
    )

    return {
        "id": case["id"],
        "question": case["question"],
        "passed": passed,
        "expected": expected,
        "actual": actual,
    }


def run_evaluation(cases=None):
    if cases is None:
        cases = EVALUATION_CASES

    results = [
        evaluate_case(case)
        for case in cases
    ]

    total = len(results)
    passed = sum(
        result["passed"]
        for result in results
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_cases": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(
            passed / total * 100, 2
        ) if total else 0.0,
        "results": results,
    }

    return report


def save_evaluation_report(
    report,
    file_path="logs/evaluation_report.json",
):
    path = Path(file_path)
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    require_database()
    report = run_evaluation()
    save_evaluation_report(report)

    print("\nEvaluation Summary")
    print("------------------")
    print(f"Total cases: {report['total_cases']}")
    print(f"Passed: {report['passed']}")
    print(f"Failed: {report['failed']}")
    print(f"Pass rate: {report['pass_rate']}%")

    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{result['id']}: {status}")
