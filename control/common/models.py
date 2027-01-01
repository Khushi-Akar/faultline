from pydantic import BaseModel


class Alert(BaseModel):
    status: str  # "firing" or "resolved"
    labels: dict[str, str]


class AlertBatch(BaseModel):
    """The part of Alertmanager's message that we use."""
    alerts: list[Alert]
