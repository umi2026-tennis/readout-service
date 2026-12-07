import os
import time

from fastapi import Header, HTTPException

SERVICE_API_KEY = os.environ.get("SERVICE_API_KEY")

MAX_SUMMARIES_PER_MINUTE = 10
recent_summary_times = []


def check_api_key(x_api_key: str | None = Header(default=None)):
    """Only let callers in if they send the right X-API-Key header."""
    if SERVICE_API_KEY is None:
        return  # no key configured (tests, local runs): let everyone in
    if x_api_key != SERVICE_API_KEY:
        raise HTTPException(status_code=401, detail="Missing or wrong X-API-Key header.")


def limit_summaries():
    """Allow at most MAX_SUMMARIES_PER_MINUTE Claude calls per minute, in total."""
    now = time.time()
    recent_summary_times[:] = [t for t in recent_summary_times if now - t < 60]
    if len(recent_summary_times) >= MAX_SUMMARIES_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many summaries right now. Try again in a minute.")
    recent_summary_times.append(now)