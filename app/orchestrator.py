
import json
import time

import logging
from .tool_executor import execute_tool



logger = logging.getLogger(__name__)




def run_agent(
    client,
    initial_response,
    tools,
    instructions,
    model="gpt-5.6",
    max_tool_rounds=5,
    metrics=None,
):
    response = initial_response

    for round_number in range(max_tool_rounds):

        function_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]

        if not function_calls:
            return response.output_text

        logger.info("Starting tool round %s", round_number + 1)

        tool_outputs = []

        for item in function_calls:
            start_time = time.perf_counter()

            result = execute_tool(
                item.name,
                item.arguments,
            )

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            # Record metrics when enabled
            if metrics is not None:
                is_error = (
                    isinstance(result, dict)
                    and "error" in result
                )

                metrics.record_tool_call(
                    duration_ms,
                    tool_name=item.name,
                    success=not is_error,
                    error_type=(
                        result.get("error_type", "UNKNOWN")
                        if is_error else None
                    ),
                )
   
   
            if metrics is not None:
                try:
                    parsed_arguments = json.loads(item.arguments)
                except (json.JSONDecodeError, TypeError):
                    parsed_arguments = None

                metrics.record_tool_trace(
                    tool_name=item.name,
                    arguments=parsed_arguments,
                )
                metrics.record_tool_result(item.name, result)

            # Log every tool execution
            logger.info(
                "Tool executed: name=%s round=%s duration_ms=%.2f",
                item.name,
                round_number + 1,
                duration_ms,
            )

            if isinstance(result, dict) and "error" in result:
                logger.warning(
                    "Tool returned error: name=%s type=%s",
                    item.name,
                    result.get("error_type", "UNKNOWN"),
                )

            # Always collect the tool output
            tool_outputs.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps(result),
            })

        # Send all tool outputs to the LLM
        start_time = time.perf_counter()

        response = client.responses.create(
            model=model,
            instructions=instructions,
            previous_response_id=response.id,
            input=tool_outputs,
            tools=tools,
        )

        llm_duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        if metrics is not None:
            metrics.record_api_response(
                response,
                llm_duration_ms,
            )

        logger.info(
            "LLM response: duration_ms=%.2f",
            llm_duration_ms,
        )

        usage = getattr(response, "usage", None)

        if usage is not None:
            logger.info(
                "Token usage: input=%s output=%s total=%s",
                usage.input_tokens,
                usage.output_tokens,
                usage.total_tokens,
            )

    # The last response may already contain the final answer
    if not any(
        item.type == "function_call"
        for item in response.output
    ):
        return response.output_text

    return "Maximum tool rounds reached."
