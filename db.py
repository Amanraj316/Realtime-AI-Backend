import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

supabase: Client = create_client(url, key)

async def create_session(user_id: str):
    """
    Creates a new session in the session_metadata table.
    Returns the new session_id.
    """
    data = {
        "user_id": user_id,
        # start_time is set automatically by the database default
    }
    response = supabase.table("session_metadata").insert(data).execute()
    # Return the UUID of the newly created session
    return response.data[0]['session_id']

async def log_event(session_id: str, role: str, content: str):
    """
    Logs a specific event (user message or AI response) to event_logs.
    """
    data = {
        "session_id": session_id,
        "role": role,
        "content": content
    }
    supabase.table("event_logs").insert(data).execute()

async def update_session_summary(session_id: str, summary: str, duration: float):
    """
    Updates the session with the final summary and duration after the call ends.
    """
    data = {
        "end_time": "now()", # Uses Postgres current timestamp
        "summary": summary,
        "duration_seconds": duration
    }
    supabase.table("session_metadata").update(data).eq("session_id", session_id).execute()

async def get_session_history(session_id: str):
    """
    Fetches the full conversation history for a session.
    Used for generating the final summary.
    """
    response = supabase.table("event_logs").select("*").eq("session_id", session_id).order("timestamp").execute()
    return response.data