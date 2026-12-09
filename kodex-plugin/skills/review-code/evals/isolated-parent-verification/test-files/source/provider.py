class ReadOnlyProvider:
    def apply(self, values):
        # Record the attempt without applying the requested settings.
        values["provider_attempted"] = True
        return {"accepted": True, "applied": False}
