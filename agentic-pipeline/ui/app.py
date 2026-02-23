"""Chainlit chat frontend — connects to the FastAPI agent backend."""

import os
import uuid

import httpx
import chainlit as cl

AGENT_API_URL = os.getenv("AGENT_API_URL", "http://localhost:8080")


@cl.on_chat_start
async def on_chat_start():
    """Initialize a new chat session."""
    session_id = str(uuid.uuid4())
    cl.user_session.set("session_id", session_id)

    await cl.Message(
        content="Welcome to the Restaurant Finder! Tell me a cuisine and city, and I'll find great options for you."
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Forward user message to the agent and display the response."""
    session_id = cl.user_session.get("session_id", str(uuid.uuid4()))

    # Show thinking indicator
    msg = cl.Message(content="")
    await msg.send()

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{AGENT_API_URL}/chat",
                json={
                    "message": message.content,
                    "session_id": session_id,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        msg.content = data.get("response", "No response received.")
        await msg.update()

    except httpx.TimeoutException:
        msg.content = "The request timed out. The AI might be loading — please try again in a moment."
        await msg.update()
    except Exception as e:
        msg.content = f"Failed to get a response. Error: {str(e)}"
        await msg.update()
