
from dataclasses import dataclass, field


@dataclass
class AgentMetrics:
    api_calls: int = 0
    tool_calls: int = 0
    successful_tool_calls: int = 0
    failed_tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    api_latency_ms: float = 0.0
    tool_latency_ms: float = 0.0
    tool_names: list[str] = field(default_factory=list)
    tool_errors: list[dict] = field(default_factory=list)
    tool_call_trace: list[dict] = field(default_factory=list)

    # Left out of summary(), so customer records are not written to the logs.
    tool_results: list[dict] = field(default_factory=list)
    last_response: object = None
    
    def record_api_response(self, response, duration_ms):
        self.last_response = response
        self.api_calls += 1
        self.api_latency_ms += duration_ms

        usage = getattr(response, "usage", None)

        if usage is not None:
            self.input_tokens += usage.input_tokens
            self.output_tokens += usage.output_tokens
            self.total_tokens += usage.total_tokens

    
    
    def record_tool_call(
        self,
        duration_ms,
        tool_name=None,
        success=True,
        error_type=None,
    ):
        self.tool_calls += 1
        self.tool_latency_ms += duration_ms

        if tool_name is not None:
            self.tool_names.append(tool_name)

        if success:
            self.successful_tool_calls += 1
        else:
            self.failed_tool_calls += 1

            self.tool_errors.append({
                "tool_name": tool_name,
                "error_type": error_type or "UNKNOWN",
            })


    def record_tool_trace(self, tool_name, arguments):
        self.tool_call_trace.append({
            "tool_name": tool_name,
            "arguments": arguments,
        })


    def record_tool_result(self, tool_name, result):
        self.tool_results.append({
            "tool_name": tool_name,
            "result": result,
        })


    def summary(self):
        return {
            "api_calls": self.api_calls,
            "tool_calls": self.tool_calls,
            "successful_tool_calls": self.successful_tool_calls,
            "failed_tool_calls": self.failed_tool_calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "api_latency_ms": round(self.api_latency_ms, 2),
            "tool_latency_ms": round(self.tool_latency_ms, 2),
            "tool_names": self.tool_names.copy(),
            "tool_errors": [error.copy() for error in self.tool_errors],
            "tool_call_trace": [
    {
        "tool_name": call["tool_name"],
        "arguments": (
            call["arguments"].copy()
            if isinstance(call["arguments"], dict)
            else call["arguments"]
        ),
    }
    for call in self.tool_call_trace
],

        }
