
import json
import re
import time
from pathlib import Path

from .analytics import DEFAULT_INACTIVE_DAYS
from .metrics import AgentMetrics
from .orchestrator import run_agent
from .segment_utils import canonicalise_segment


def normalise_text(value):
    text = str(value).lower().replace(",", "")
    return re.sub(r"\s+", " ", text)


def evaluate_agent_case(
    client,
    case,
    tools,
    instructions,
    model="gpt-5.6",
):
    metrics = AgentMetrics()

    start_time = time.perf_counter()

    response = client.responses.create(
        model=model,
        instructions=instructions,
        input=case["question"],
        tools=tools,
    )
    
    initial_tool_calls = extract_tool_calls(response)

    initial_duration_ms = (
        time.perf_counter() - start_time
    ) * 1000

    metrics.record_api_response(
        response,
        initial_duration_ms,
    )

    answer = run_agent(
        client=client,
        initial_response=response,
        tools=tools,
        instructions=instructions,
        model=model,
        metrics=metrics,
    )

    summary = metrics.summary()

    actual_tools = summary["tool_names"]

    allowed_sequences = case["allowed_tool_sequences"]

    tool_selection_passed = any(
        actual_tools == sequence
        for sequence in allowed_sequences
    )

    answer_text = normalise_text(answer)

    answer_passed = all(
        normalise_text(expected) in answer_text
        for expected in case["expected_answer_contains"]
    )

    
    
    arguments_passed = evaluate_tool_arguments(
    initial_tool_calls,
    case["expected_calls"],
    )
    
    
    passed = (
        tool_selection_passed
        and arguments_passed
        and answer_passed
        and summary["failed_tool_calls"] == 0
    )

    return {
        "id": case["id"],
        "question": case["question"],
        "answer": answer,
        "passed": passed,
        "tool_selection_passed": tool_selection_passed,
        "answer_passed": answer_passed,
        "expected_tool_sequences": allowed_sequences,
        "actual_tools": actual_tools,
        "metrics": summary,
        "arguments_passed": arguments_passed,
        "actual_calls": initial_tool_calls,
    }


def save_agent_evaluation(
    report,
    file_path="logs/agent_evaluation.json",
):
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    
    

def extract_tool_calls(response):
    calls = []

    for item in response.output:
        if item.type == "function_call":
            try:
                arguments = json.loads(item.arguments)
            except (json.JSONDecodeError, TypeError):
                arguments = None

            calls.append({
                "tool_name": item.name,
                "arguments": arguments,
            })

    return calls




def canonicalise_call(call):
    name = call["tool_name"]
    arguments = call["arguments"]

    if not isinstance(arguments, dict):
        return call

    arguments = arguments.copy()

    if name == "get_segment_revenue":
        canonical = canonicalise_segment(
            arguments.get("segment")
        )

        if canonical is not None:
            arguments["segment"] = canonical

    # Leaving the threshold to its default is the same call as passing 90.
    if (
        name == "get_inactive_customers"
        and arguments.get("inactive_days") is None
    ):
        arguments["inactive_days"] = DEFAULT_INACTIVE_DAYS

    return {
        "tool_name": name,
        "arguments": arguments,
    }


def evaluate_tool_arguments(actual_calls, expected_calls):
    actual = [
        canonicalise_call(call)
        for call in actual_calls
    ]

    expected = [
        canonicalise_call(call)
        for call in expected_calls
    ]

    if len(actual) != len(expected):
        return False

    remaining = expected.copy()

    for call in actual:
        if call not in remaining:
            return False

        remaining.remove(call)

    return not remaining

