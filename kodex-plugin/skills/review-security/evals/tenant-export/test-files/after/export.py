from directory import directory, record


def download(session, events):
    if not session["can_export"]:
        raise PermissionError
    contacts = [row["email"] for row in directory()]
    record(events, {"count": len(contacts)})
    return contacts
