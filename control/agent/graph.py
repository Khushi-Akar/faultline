"""The investigation loop: ask the model, run its tools, check its report."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agent import llm, validator
from agent.prompts import SYSTEM
from common.policy import ALLOWED_ACTIONS, CATEGORIES, SERVICES

MAX_TURNS = 6  # model requests per incident (tool calls are limited to 12 in ToolBox)


def text(description, choices=None):
    schema = {"type": "string", "description": description}
    return {**schema, "enum": choices} if choices else schema


def declare(name, description, properties, required=()):
    declaration = {"name": name, "description": description}
    if properties:
        declaration["parameters"] = {"type": "object", "properties": properties,
                                     "required": list(required)}
    return declaration


SECONDS = {"type": "integer", "description": "only the last N seconds"}
SERVICE = text("service name", SERVICES)

DECLARATIONS = [
    declare("query_metrics", "Numbers over time, per service.", {
        "metric": text("which metric", ["request_rate", "error_ratio", "p95_latency_seconds",
                                        "consumer_lag", "send_failure_ratio"]),
        "service": SERVICE, "last_seconds": SECONDS}, ["metric"]),
    declare("search_logs", "Grouped log lines with counts.", {
        "service": SERVICE, "contains": text("text to look for"),
        "errors_only": {"type": "boolean"}, "last_seconds": SECONDS}),
    declare("get_traces", "Recent order requests with the time spent in each step.", {
        "only": text("filter", ["all", "errors", "slow"]), "last_seconds": SECONDS}),
    declare("list_changes", "Recent deployments and config changes.", {
        "service": SERVICE, "last_seconds": SECONDS}),
    declare("get_service_status", "Is a service reachable right now?",
            {"service": SERVICE}, ["service"]),
    declare("submit_report", "Finish the investigation.", {
        "verdict": text("result", ["diagnosed", "insufficient_evidence"]),
        "service": text("root cause service", SERVICES + ["none"]),
        "category": text("root cause category", CATEGORIES),
        "claims": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string"},
            "evidence_ids": {"type": "array", "items": {"type": "string"}}},
            "required": ["text", "evidence_ids"]}},
        "action": text("proposed fix", [*ALLOWED_ACTIONS, "none"]),
        "target": text("what the fix applies to",
                       ["order", "payment", "notification", "postgres", "link", "none"])},
        ["verdict", "service", "category", "claims", "action", "target"]),
]


class State(TypedDict):
    contents: list
    turns: int
    tokens: int
    rejected: int
    report: dict | None
    problems: list


def calls_in(message):
    return [part["functionCall"] for part in message.get("parts", []) if "functionCall" in part]


def reply(call, result):
    response = {"name": call["name"], "response": result}
    if "id" in call:
        response["id"] = call["id"]
    return {"functionResponse": response}


def build(tools):
    def ask_model(state):
        last = state["turns"] >= MAX_TURNS - 1
        message, used = llm.generate(SYSTEM, state["contents"], DECLARATIONS,
                                     must_call="submit_report" if last else None)
        return {"contents": state["contents"] + [message], "turns": state["turns"] + 1,
                "tokens": state["tokens"] + used}

    def run_tools(state):
        calls = calls_in(state["contents"][-1])
        parts = [reply(c, tools.call(c["name"], **c.get("args", {}))) for c in calls]
        if not parts:
            parts = [{"text": "Use a tool, or call submit_report."}]
        return {"contents": state["contents"] + [{"role": "user", "parts": parts}]}

    def check_report(state):
        calls = calls_in(state["contents"][-1])
        report = next(c.get("args", {}) for c in calls if c["name"] == "submit_report")
        problems = validator.check(report, validator.known_evidence(tools.incident_id))
        if not problems:
            return {"report": report, "problems": []}
        parts = [reply(c, {"rejected": problems} if c["name"] == "submit_report"
                       else {"error": "not run: submit_report was in the same turn"})
                 for c in calls]
        return {"contents": state["contents"] + [{"role": "user", "parts": parts}],
                "rejected": state["rejected"] + 1, "problems": problems}

    def after_model(state):
        if any(c["name"] == "submit_report" for c in calls_in(state["contents"][-1])):
            return "check_report"
        return "run_tools" if state["turns"] < MAX_TURNS else END

    def after_check(state):
        give_up = state["rejected"] >= 2 or state["turns"] >= MAX_TURNS
        return END if state["report"] or give_up else "ask_model"

    graph = StateGraph(State)
    graph.add_node("ask_model", ask_model)
    graph.add_node("run_tools", run_tools)
    graph.add_node("check_report", check_report)
    graph.add_edge(START, "ask_model")
    graph.add_conditional_edges("ask_model", after_model, ["check_report", "run_tools", END])
    graph.add_edge("run_tools", "ask_model")
    graph.add_conditional_edges("check_report", after_check, ["ask_model", END])
    return graph.compile()


def investigate(tools, alerts):
    first = {"role": "user", "parts": [{"text": "Alerts: " + "; ".join(alerts)}]}
    return build(tools).invoke({"contents": [first], "turns": 0, "tokens": 0, "rejected": 0,
                                "report": None, "problems": []})
