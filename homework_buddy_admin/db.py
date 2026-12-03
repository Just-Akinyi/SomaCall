"""Agent-side Supabase logging. Uses the SERVICE ROLE key; keep it server-side only."""
import os
from datetime import datetime, timezone
from supabase import create_client, Client

_client: Client | None = None


def _db() -> Client:
    global _client
    if _client is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise RuntimeError("Agent requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY")
        _client = create_client(url, key)
    return _client


def log_event(event_type: str, phone_number: str | None = None, details: str | None = None,
              call_id: str | None = None, room_name: str | None = None):
    return _db().table("tutor_events").insert({
        "event_type": event_type, "phone_number": phone_number,
        "details": details, "call_id": call_id, "room_name": room_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()


def start_call(call_id: str, room_name: str, phone_number: str | None = None,
               direction: str = "inbound", subject: str | None = None,
               grade_level: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    return _db().table("call_logs").upsert({
        "call_id": call_id, "room_name": room_name, "phone_number": phone_number,
        "direction": direction, "status": "started", "started_at": now,
        "subject": subject, "grade_level": grade_level,
    }, on_conflict="call_id").execute()


def finish_call(call_id: str, status: str = "completed", duration_seconds: int = 0,
                error: str | None = None, summary: str | None = None):
    return _db().table("call_logs").update({
        "status": status, "ended_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": max(0, int(duration_seconds)), "error": error,
        "summary": summary,
    }).eq("call_id", call_id).execute()
