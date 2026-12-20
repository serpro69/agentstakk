def publish(events, contacts):
    details = {"count": len(contacts)}
    if contacts:
        details["sample"] = contacts[0]
    events.append(details)
