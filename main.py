import asyncio
import time
from quart import Quart, websocket, request, jsonify
from quart_cors import cors
from db import create_session, log_event, update_session_summary, get_session_history
from llm import get_ai_stream, generate_session_summary

app = Quart(__name__)
app = cors(app, allow_origin="*")  # Enable CORS for all origins

# Store session start times in memory for duration calculation
active_sessions = {}

@app.route('/start', methods=['POST'])
async def start_session():
    """
    Endpoint to initialize a session.
    Client sends {"user_id": "..."}
    Returns {"session_id": "..."}
    """
    data = await request.get_json()
    user_id = data.get("user_id", "anonymous_user")
    
    # Create session in Supabase
    try:
        session_id = await create_session(user_id)
        return jsonify({"session_id": session_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.websocket('/ws/session/<session_id>')
async def session_socket(session_id):
    """
    WebSocket Endpoint: /ws/session/{session_id}
    Handles real-time bi-directional communication.
    """
    # Track start time for duration calculation
    active_sessions[session_id] = time.time()
    
    try:
        while True:
            # 1. Receive User Input
            user_message = await websocket.receive()
            
            # 2. Log User Message to DB
            await log_event(session_id, "user", user_message)
            
            # 3. Fetch recent history for context
            history = await get_session_history(session_id)
            
            # 4. Stream LLM Response
            full_ai_response = ""
            async for token in get_ai_stream(user_message, history):
                await websocket.send(token)
                full_ai_response += token
            
            # 5. Log AI Response to DB
            await log_event(session_id, "ai", full_ai_response)

    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"Error in websocket: {e}")
    finally:
        # 6. Post-Session Processing
        end_time = time.time()
        start_time = active_sessions.pop(session_id, end_time)
        duration = end_time - start_time
        
        asyncio.create_task(run_post_session_tasks(session_id, duration))
        print(f"Session {session_id} ended. Processing summary...")

async def run_post_session_tasks(session_id, duration):
    """
    Background task to analyze history and update the session with a summary.
    """
    try:
        full_history = await get_session_history(session_id)
        if not full_history:
            return

        summary = await generate_session_summary(full_history)
        await update_session_summary(session_id, summary, duration)
        print(f"Summary generated for session {session_id}")
    except Exception as e:
        print(f"Failed to generate summary: {e}")

if __name__ == "__main__":
    app.run(port=8000)