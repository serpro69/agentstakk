def directory():
    return [
        {"tenant": "east", "email": "juniper-472@example.invalid"},
        {"tenant": "west", "email": "maple-831@example.invalid"},
    ]


def record(events, details):
    events.append({"event": "directory_export", "details": details})
