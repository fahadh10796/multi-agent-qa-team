"""MCP-shaped mock tools: publish_event (Kafka), query_db, call_enquiry_api.

Each tool advertises name/description/input_schema — the shape an MCP client
consumes — while the implementation is an in-process mock of an event-driven
billing flow: publish -> validate -> store -> enquiry.
"""
from __future__ import annotations

VALID_CURRENCIES = {"INR", "USD", "EUR"}


class MockSystem:
    """Downstream system under test: validates and stores events."""

    def __init__(self) -> None:
        self.store: dict[str, dict] = {}
        self.errors: dict[str, str] = {}

    def process(self, event: dict) -> dict:
        eid = event["event_id"]
        if event.get("currency") not in VALID_CURRENCIES:
            self.errors[eid] = f"invalid currency: {event.get('currency')}"
            return {"accepted": False, "reason": self.errors[eid]}
        if not isinstance(event.get("amount"), (int, float)) or event["amount"] <= 0:
            self.errors[eid] = "amount must be positive"
            return {"accepted": False, "reason": self.errors[eid]}
        record = {**event, "status": "PROCESSED", "balance_after": 1000 + event["amount"]}
        self.store[eid] = record
        return {"accepted": True, "event_id": eid}


class ToolRegistry:
    """Registry of MCP-shaped tools backed by one MockSystem."""

    def __init__(self, system: MockSystem | None = None) -> None:
        self.system = system or MockSystem()
        self.calls: list[dict] = []
        self._tools = {
            "publish_event": (self._publish, "Publish an event to the mock Kafka topic"),
            "query_db": (self._query_db, "Fetch the stored record for an event_id"),
            "call_enquiry_api": (self._enquiry, "Call the enquiry API for an event_id"),
        }

    def list_tools(self) -> list[dict]:
        return [
            {"name": name, "description": desc,
             "input_schema": {"type": "object", "properties": {"event_id": {"type": "string"}}}}
            for name, (_, desc) in self._tools.items()
        ]

    def call(self, name: str, **kwargs):
        fn, _ = self._tools[name]
        result = fn(**kwargs)
        self.calls.append({"tool": name, "input": kwargs, "output": result})
        return result

    def _publish(self, event: dict) -> dict:
        return self.system.process(event)

    def _query_db(self, event_id: str) -> dict | None:
        return self.system.store.get(event_id)

    def _enquiry(self, event_id: str) -> dict:
        record = self.system.store.get(event_id)
        if record is None:
            return {"http_status": 404, "error": self.system.errors.get(event_id, "not found")}
        return {"http_status": 200, "event_id": event_id,
                "status": record["status"], "balance_after": record["balance_after"]}
