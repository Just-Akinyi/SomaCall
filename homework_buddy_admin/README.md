# Homework Buddy — Supabase integration starter

This updates the original Streamlit admin MVP to use Supabase PostgreSQL. It includes admin sign-in, RLS-protected dashboard reads, learner/call/event tables, and server-side call logging helpers for the LiveKit agent.

## 1. Create Supabase tables

1. Create a Supabase project at https://supabase.com.
2. Open **SQL Editor** and run all of `schema.sql`.
3. In **Project Settings → API**, copy the Project URL and anon/public key.
4. In **Authentication → Users**, create your admin user (email/password).
5. Copy that user's UUID and run this in SQL Editor:

```sql
insert into public.admin_users (user_id)
values ('PASTE-ADMIN-AUTH-USER-UUID-HERE');
```

Only explicitly listed admin UUIDs can read dashboard tables. Do not make tables publicly readable.

## 2. Configure the dashboard

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `SUPABASE_URL` and `SUPABASE_ANON_KEY` in `.env`, then run:

```bash
streamlit run app.py
```

On Windows, activate with `.venv\\Scripts\\Activate.ps1`.

For deployment, set these as private environment variables or Streamlit secrets. Never commit `.env`.

## 3. Connect the existing LiveKit agent

Install the same requirements in the agent environment and set these server-side environment variables:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (Supabase Project Settings → API; secret/service-role key)

Copy `db.py` beside the LiveKit worker. Use the lifecycle helper in `agent_integration.py` as a pattern:

```python
from agent_integration import begin_call, end_call

# After you have the SIP participant and phone number:
call_id, call_started = begin_call(
    room_name=ctx.room.name,
    phone_number=student_phone,
    direction="outbound" if is_callback else "inbound",
)

# In the job/session cleanup or finally block:
end_call(call_id, call_started, status="completed")
```

If the session fails, call `end_call(..., status="failed", error=str(exc))` from the exception/finally path. Ensure the call ID and timer are initialised before entering the try/finally block. Do not call `end_call` immediately after `session.start()` if that call only starts the session and returns while the room remains active.

**Important:** the flash-call callback flow still needs a reliable Sautikit missed-call/call-status webhook or provider event. A caller hanging up before the SIP participant joins may not create a LiveKit participant for the worker to inspect. This scaffold does not claim to implement that provider webhook.

## 4. Current integration status

- Dashboard → Supabase: implemented in this project; requires your Supabase project, SQL setup and credentials.
- Dashboard admin sign-in: implemented; requires creating an Auth user and allow-listing its UUID.
- LiveKit agent → Supabase: helper functions implemented; must be inserted into your actual worker's call-start and call-end lifecycle.
- Sautikit SIP: remains in your existing worker/configuration; credentials and trunk/dispatch settings must be tested in your environment.
- Learner registration/progress: database table exists, but registration and lesson/progress workflows are not implemented yet.
- Callback webhook: not implemented; requires Sautikit's actual webhook/event contract.

## Security notes

The service-role key bypasses Row Level Security. Keep it only in the private LiveKit agent environment. The dashboard must use the anon/public key plus authenticated user session. Do not store raw child transcripts or unnecessary personal information. Add retention/deletion rules, audit trails, backups, and deployment HTTPS before public launch. Review Kenya's applicable data-protection requirements before collecting children's data.
