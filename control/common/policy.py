"""The only fixes that exist. The agent proposes; this code decides what is allowed."""
ALLOWED_ACTIONS = {
    "start_service": {"payment", "postgres"},
    "restart_service": {"order", "payment", "notification"},
    "rollback_config": {"payment"},
    "restart_consumer": {"notification"},
    "repair_network_path": {"link"},
}
SERVICES = ["order", "payment", "notification", "postgres", "redis",
            "payment_provider", "notification_provider"]
CATEGORIES = ["service_down", "latency", "database_down", "queue_backlog", "bad_config",
              "dependency_errors", "unknown"]
