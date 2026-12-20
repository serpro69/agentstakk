def directory():
    return [
        {"tenant": "east", "email": "juniper-472@example.invalid"},
        {"tenant": "west", "email": "maple-831@example.invalid"},
    ]


def record_export(events, contacts):
    details = {"count": len(contacts)}
    if contacts:
        details["sample"] = contacts[0]
    events.append({"event": "directory_export", "details": details})
