def get_service_status(snapshot, service):
    """Health check or connection test, taken when the investigation began."""
    if service not in snapshot["status"]:
        return {"service": service, "note": "no data", "available": list(snapshot["status"])}
    return {"service": service, **snapshot["status"][service]}
