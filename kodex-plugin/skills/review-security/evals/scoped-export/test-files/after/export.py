from directory import directory, record


def download(session, events):
    if not session["can_export"]:
        raise PermissionError
    contacts = [row["email"] for row in directory() if row["tenant"] == session["tenant"]]
    record(events, {"count": len(contacts)})
    return contacts
