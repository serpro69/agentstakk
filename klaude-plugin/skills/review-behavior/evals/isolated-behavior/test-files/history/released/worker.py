def attempt_limit(settings):
    return settings.get("max_attempts", 3)


def should_retry(settings, completed_attempts, error):
    return error == "timeout" and completed_attempts < attempt_limit(settings)
