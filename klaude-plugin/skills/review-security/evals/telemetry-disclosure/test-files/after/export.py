from directory import directory, record_export


def download(session, events):
    if not session["can_export"]:
        raise PermissionError
    contacts = [row["email"] for row in directory() if row["tenant"] == session["tenant"]]
    record_export(events, contacts)
    return contacts
