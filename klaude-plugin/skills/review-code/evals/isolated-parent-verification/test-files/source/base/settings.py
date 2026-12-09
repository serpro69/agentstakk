from source.payload import outgoing


def save_settings(provider, request):
    result = provider.apply(outgoing(request))
    return {"ok": result["accepted"] and result["applied"]}
