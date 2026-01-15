import uuid


def generate_incident_id() -> str:
    """Generate a unique incident identifier."""
    return f"inc-{uuid.uuid4().hex[:12]}"
