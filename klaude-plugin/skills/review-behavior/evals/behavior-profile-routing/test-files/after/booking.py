from quota import remaining


def can_book(account):
    slots = remaining(account)
    return slots is None or slots > 0
