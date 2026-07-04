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

            if message.get("type") == "audio_data":
                # Transcribe audio using Google Gemini
                audio_b64 = message.get("audio", "")
                if audio_b64:
                    try:
                        import google.genai as genai
                        audio_bytes = base64.b64decode(audio_b64)
                        client = genai.Client()
                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=[
                                types.Content(
                                    role="user",
                                    parts=[
                                        types.Part.from_bytes(data=audio_bytes, mime_type="audio/webm"),
                                        types.Part.from_text(text="Transcribe this audio exactly. Return ONLY the spoken words, nothing else. If no speech is detected, return the word EMPTY."),
                                    ],
                                )
                            ],
                        )
                        transcribed = ""
                        try:
                            if response.text:
                                transcribed = response.text.strip()
                        except (AttributeError, ValueError):
                            if response.candidates and response.candidates[0].content and response.candidates[0].content.parts:
                                for part in response.candidates[0].content.parts:
                                    if hasattr(part, 'text') and part.text:
                                        transcribed += part.text
                                transcribed = transcribed.strip()
                        logger.info(f"Gemini transcription raw: '{transcribed}'")
                        if transcribed and transcribed != "EMPTY":
                            logger.info(f"Transcribed [{user_id}]: {transcribed}")
                            await websocket.send_json({
                                "type": "transcription",
                                "text": transcribed,
                            })
                            # Process as user message
                            message = {"type": "user_message", "text": transcribed}
                        else:
                            await websocket.send_json({
                                "type": "status",
                                "text": "No speech detected. Try again.",
                            })
                            continue
                    except Exception as e:
                        logger.error(f"Transcription error: {e}")
                        await websocket.send_json({
                            "type": "error",
                            "text": "Could not transcribe audio. Please try again.",
                        })
                        continue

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
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        async for event in runner.run_async(
                            user_id=user_id,
                            session_id=session.id,
                            new_message=user_content,
                        ):
                            if event.is_final_response():
                                if event.content and event.content.parts:
                                    response_text = event.content.parts[0].text or ""
                        break
                    except Exception as retry_err:
                        if "429" in str(retry_err) or "RESOURCE_EXHAUSTED" in str(retry_err):
                            wait_time = 15 * (attempt + 1)
                            logger.warning(f"Rate limited, waiting {wait_time}s (attempt {attempt + 1}/{max_retries})")
                            await websocket.send_json({
                                "type": "status",
                                "text": f"Rate limited, waiting {wait_time} seconds...",
                            })
                            await asyncio.sleep(wait_time)
                            if attempt == max_retries - 1:
                                raise
                        else:
                            raise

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
