"""Nightly jobs. Register a job with @nightly(hour)."""

JOBS = {}


def nightly(hour):
    def register(func):
        JOBS[func.__name__] = (hour, func)
        return func

    return register
