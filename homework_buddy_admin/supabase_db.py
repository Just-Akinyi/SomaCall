
import os
import streamlit as st
from supabase import create_client


def _settings():
    """Load Supabase credentials from Streamlit secrets or environment."""
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")
    except Exception:
        url = ""
        key = ""

    url = url or os.getenv("SUPABASE_URL", "")
    key = key or os.getenv("SUPABASE_KEY", "")

    if not url or not key:
        raise ValueError(
            "Missing Supabase credentials. Add SUPABASE_URL "
            "and SUPABASE_KEY to .streamlit/secrets.toml "
            "or environment variables."
        )

    return url.strip(), key.strip()


def public_client():
    """
    Create a Supabase client using the public/anon key.
    Used for administrator authentication.
    """
    url, key = _settings()
    return create_client(url, key)


def user_client(access_token):
    """
    Create a Supabase client authenticated as the signed-in user.
    The user's JWT is used for database requests and RLS policies.
    """
    if not access_token:
        raise ValueError("A valid user access token is required.")

    url, key = _settings()
    client = create_client(url, key)

    # Apply the signed-in user's JWT to PostgREST requests.
    client.postgrest.auth(access_token)

    return client


def is_admin(client, user_id):
    """
    Check whether a user's UUID exists in public.admin_users.
    Expected column: user_id
    """
    if not user_id:
        return False

    try:
        response = (
            client.table("admin_users")
            .select("user_id")
            .eq("user_id", str(user_id))
            .limit(1)
            .execute()
        )

        return bool(response.data)

    except Exception as exc:
        raise RuntimeError(
            f"Could not verify administrator permissions: {exc}"
        ) from exc


def fetch_rows(client, table_name, limit=1000):
    """
    Fetch records from a Supabase table.

    Args:
        client: Authenticated Supabase client.
        table_name: Database table name.
        limit: Maximum number of records to retrieve.
    """
    allowed_tables = {
        "call_logs",
        "tutor_events",
        "learners",
    }

    if table_name not in allowed_tables:
        raise ValueError(f"Table not allowed: {table_name}")

    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    limit = min(limit, 5000)

    try:
        response = (
            client.table(table_name)
            .select("*")
            .limit(limit)
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise RuntimeError(
            f"Failed to fetch {table_name}: {exc}"
        ) from exc

# """Supabase data access for the Homework Buddy admin dashboard."""
# import os
# import streamlit as st
# from dotenv import load_dotenv

# load_dotenv()
# from supabase import create_client, Client


# def _settings():
#     url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", ""))
#     key = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))
#     if not url or not key:
#         raise RuntimeError("Set SUPABASE_URL and SUPABASE_ANON_KEY in .env or Streamlit secrets.")
#     return url, key


# def public_client() -> Client:
#     url, key = _settings()
#     return create_client(url, key)


# def user_client(access_token: str) -> Client:
#     client = public_client()
#     client.postgrest.auth(access_token)
#     return client


# def is_admin(client: Client, user_id: str) -> bool:
#     result = client.table("admin_users").select("user_id").eq("user_id", user_id).limit(1).execute()
#     return bool(result.data)


# def fetch_rows(client: Client, table: str, limit: int = 500):
#     return client.table(table).select("*").order("created_at", desc=True).limit(limit).execute().data
