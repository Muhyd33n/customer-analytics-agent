import time
from dataclasses import dataclass

from .agent_config import AGENT_INSTRUCTIONS, MODEL, TOOLS
from .metrics import AgentMetrics
from .orchestrator import run_agent


@dataclass
class AgentAnswer:
    text: str
    metrics: AgentMetrics
    # Pass this back as previous_response_id to ask a follow-up question.
    # None means the agent stopped before it finished.
    response_id: str | None


def answer_question(client, question, previous_response_id=None):
    """Answer one question. Shared by the terminal and web interfaces."""
    metrics = AgentMetrics()
    request = {}

    if previous_response_id is not None:
        request["previous_response_id"] = previous_response_id

    start_time = time.perf_counter()

    response = client.responses.create(
        model=MODEL,
        instructions=AGENT_INSTRUCTIONS,
        input=question,
        tools=TOOLS,
        **request,
    )

    metrics.record_api_response(
        response,
        (time.perf_counter() - start_time) * 1000,
    )

    text = run_agent(
        client=client,
        initial_response=response,
        tools=TOOLS,
        instructions=AGENT_INSTRUCTIONS,
        model=MODEL,
        metrics=metrics,
    )

    last_response = metrics.last_response
    finished = not any(
        item.type == "function_call" for item in last_response.output
    )

    return AgentAnswer(
        text=text,
        metrics=metrics,
        response_id=last_response.id if finished else None,
    )
