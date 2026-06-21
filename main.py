"""
Aria Voice Web Agent — FastAPI server with WebSocket voice pipeline.

This server connects the accessible web frontend to the ADK multi-agent system.
Voice commands arrive as text (transcribed by the browser's Web Speech API),
are processed by the Aria agent, and responses are returned with TTS audio.
"""

import asyncio
import base64
import json
import logging
import os
import uuid

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.orchestrator import root_agent
from voice.tts import AriaTTS

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("aria.server")

app = FastAPI(
    title="Aria - Voice Web Accessibility Agent",
    description="AI-powered voice assistant for visually impaired web browsing",
    version="1.0.0",
)

tts = AriaTTS()
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name="aria",
    session_service=session_service,
)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "tts_available": tts.is_available,
        "agent": "AriaOrchestrator",
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    session = await session_service.create_session(
        app_name="aria",
        user_id=user_id,
    )
    logger.info(f"New session: user={user_id}, session={session.id}")

    # Send welcome message
    welcome_text = (
        "Hello! I'm Aria, your voice-powered web browsing assistant. "
        "I can help you navigate websites, read page content, fill forms, "
        "and interact with web pages. Just tell me what you'd like to do. "
        "For example, say 'Go to Wikipedia' or 'Search for today's news'."
    )
    welcome_audio = await tts.synthesize(welcome_text)
    await websocket.send_json({
        "type": "agent_response",
        "text": welcome_text,
        "audio": base64.b64encode(welcome_audio).decode() if welcome_audio else None,
    })

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") != "user_message":
                continue

            user_text = message.get("text", "").strip()
            if not user_text:
                continue

            logger.info(f"User [{user_id}]: {user_text}")

            await websocket.send_json({
                "type": "status",
                "text": "Processing your request...",
            })

            try:
                user_content = types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=user_text)],
                )

                response_text = ""
                async for event in runner.run_async(
                    user_id=user_id,
                    session_id=session.id,
                    new_message=user_content,
                ):
                    if event.is_final_response():
                        if event.content and event.content.parts:
                            response_text = event.content.parts[0].text or ""

                if not response_text:
                    response_text = (
                        "I'm sorry, I couldn't process that request. "
                        "Could you try rephrasing it?"
                    )

                logger.info(f"Aria [{user_id}]: {response_text[:100]}...")

                audio_bytes = await tts.synthesize(response_text)
                audio_b64 = (
                    base64.b64encode(audio_bytes).decode() if audio_bytes else None
                )

                await websocket.send_json({
                    "type": "agent_response",
                    "text": response_text,
                    "audio": audio_b64,
                })

            except Exception as e:
                logger.error(f"Agent error: {e}", exc_info=True)
                error_text = (
                    "I encountered an error while processing your request. "
                    "Please try again."
                )
                error_audio = await tts.synthesize(error_text)
                await websocket.send_json({
                    "type": "error",
                    "text": error_text,
                    "audio": (
                        base64.b64encode(error_audio).decode()
                        if error_audio
                        else None
                    ),
                })

    except WebSocketDisconnect:
        logger.info(f"Session ended: user={user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)


if __name__ == "__main__":
    port = int(os.getenv("SERVER_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
