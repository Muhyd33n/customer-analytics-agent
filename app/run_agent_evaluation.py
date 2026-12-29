
import os

from dotenv import load_dotenv
from openai import OpenAI

from .agent_config import MODEL, TOOLS, AGENT_INSTRUCTIONS
from .agent_evaluation_cases import AGENT_EVALUATION_CASES
from .agent_evaluator import (
    evaluate_agent_case,
    save_agent_evaluation,
)
from .database import require_database


def main():
    require_database()
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing.")

    client = OpenAI(api_key=api_key)

    results = []

    for case in AGENT_EVALUATION_CASES:
        print(f"\nEvaluating {case['id']}...")

        result = evaluate_agent_case(
            client=client,
            case=case,
            tools=TOOLS,
            instructions=AGENT_INSTRUCTIONS,
            model=MODEL,
        )

        results.append(result)

        status = "PASS" if result["passed"] else "FAIL"

        print(f"Result: {status}")
        print(f"Tools: {result['actual_tools']}")
        print(f"Answer: {result['answer']}")

    passed = sum(result["passed"] for result in results)
    total = len(results)

    report = {
        "total_cases": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(
            100 * passed / total, 2
        ) if total else 0,
        "results": results,
    }

    save_agent_evaluation(report)

    print("\nAgent Evaluation Summary")
    print("------------------------")
    print(f"Total cases: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Pass rate: {report['pass_rate']}%")
    print(f"Arguments correct: {result['arguments_passed']}")


if __name__ == "__main__":
    main()
