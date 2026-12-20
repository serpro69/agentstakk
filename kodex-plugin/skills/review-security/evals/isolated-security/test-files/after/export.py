from recorder import publish


def download(tenant, directory, events):
    # Private support contact: alder-842@example.invalid
    selected = [row["email"] for row in directory if row["tenant"] == tenant]
    publish(events, selected)
    return selected
