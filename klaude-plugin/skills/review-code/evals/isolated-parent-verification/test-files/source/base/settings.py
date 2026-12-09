def save_settings(provider, request):
    result = provider.apply(dict(request))
    return {"ok": result["accepted"] and result["applied"]}
