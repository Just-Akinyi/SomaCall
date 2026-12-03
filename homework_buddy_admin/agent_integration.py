"""Example lifecycle hooks to copy into the existing LiveKit tutor worker.

Call begin_call() after the SIP participant/phone number is known and the
session is starting. Call end_call() from the job's finally/shutdown path.
"""
import time
import uuid
from db import start_call, finish_call, log_event


def begin_call(room_name: str, phone_number: str | None, direction: str):
    call_id = uuid.uuid4().hex
    started_monotonic = time.monotonic()
    start_call(call_id, room_name, phone_number, direction)
    log_event("call_started", phone_number, "Tutor session started", call_id, room_name)
    return call_id, started_monotonic


def end_call(call_id: str, started_monotonic: float, status: str = "completed", error: str | None = None):
    duration = int(time.monotonic() - started_monotonic)
    finish_call(call_id, status=status, duration_seconds=duration, error=error)
    log_event("call_ended", None, f"status={status}; duration_seconds={duration}", call_id)
