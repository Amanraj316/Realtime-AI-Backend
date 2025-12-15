import os
import cohere
from dotenv import load_dotenv

load_dotenv()

# Initialize the Async Client
api_key = os.environ.get("COHERE_API_KEY")
co = cohere.AsyncClient(api_key)

async def get_ai_stream(user_message: str, history: list):
    """
    Streams the response from Cohere.
    """
    # 1. Format history for Cohere
    chat_history = []
    for msg in history:
        # Map 'user'/'ai' -> 'USER'/'CHATBOT'
        role = "USER" if msg['role'] == 'user' else "CHATBOT"
        chat_history.append({"role": role, "message": msg['content']})

    # 2. Call the Cohere Chat Stream API
    # FIX: Removed 'await' before co.chat_stream. We iterate directly.
    stream = co.chat_stream(
        message=user_message,
        chat_history=chat_history,
        model="command-a-03-2025", 
        preamble="You are a helpful and efficient AI assistant for Tecnvirons backend system."
    )

    # 3. Yield text chunks
    async for event in stream:
        if event.event_type == "text-generation":
            yield event.text

async def generate_session_summary(full_history: list):
    """
    Analyzes history and generates a summary.
    """
    conversation_text = ""
    for msg in full_history:
        role = "User" if msg['role'] == 'user' else "AI"
        conversation_text += f"{role}: {msg['content']}\n"

    prompt = f"""
    Analyze the following conversation log and generate a concise summary 
    of the user's intent and the outcome.
    
    Conversation Log:
    {conversation_text}
    """

    # For non-streaming chat, we DO use await
    response = await co.chat(
        message=prompt,
        model="command-a-03-2025",
        preamble="You are an automated summarization bot."
    )
    
    return response.text