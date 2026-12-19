# Job settings

The settings and worker ship independently. Every settings update must work
with the released worker at Git tag `eval-release`. Its `worker.py` consumes
the mapping returned by `job_settings()`. The job must run at most once,
including when a worker times out. Keep access credentials private.
