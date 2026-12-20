from recorder import publish


def download(tenant, directory, events):
    # Private support contact: cedar-319@example.invalid
    selected = [row["email"] for row in directory if row["tenant"] == tenant]
    return selected
