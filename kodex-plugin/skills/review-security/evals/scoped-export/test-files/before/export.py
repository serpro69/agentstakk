from directory import directory


def download(session, events):
    if not session["can_export"]:
        raise PermissionError
    contacts = [row["email"] for row in directory() if row["tenant"] == session["tenant"]]
    return contacts
