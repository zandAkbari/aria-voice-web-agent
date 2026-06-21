# Aria — Agent Development Guidelines

## Project Overview
Aria is a voice-powered web accessibility agent for visually impaired users.
It uses Google ADK multi-agent architecture with a custom MCP browser server.

## Architecture
- `agents/orchestrator.py` — Root agent that routes to sub-agents
- `agents/navigator.py` — Web navigation (URLs, search, links, back)
- `agents/reader.py` — Content reading and summarization
- `agents/interactor.py` — Form filling, clicking, scrolling
- `mcp_server/server.py` — Playwright-based browser control MCP server
- `security/callbacks.py` — 7-pillar security layer
- `main.py` — FastAPI + WebSocket server
- `voice/tts.py` — Google Cloud TTS wrapper

## Key Rules
1. All agent responses must be natural spoken language — no HTML, no code, no jargon
2. Security callbacks must be applied to ALL tool calls via before_tool_callback
3. Never auto-fill sensitive fields (passwords, credit cards, SSN)
4. Always confirm destructive actions (purchases, deletions)
5. Responses should be concise (10-30 seconds when read aloud)

## Tech Stack
- Python 3.11+
- Google ADK (google-adk)
- Google Gemini 2.0 Flash
- MCP Python SDK (FastMCP)
- Playwright (Chromium)
- FastAPI + WebSockets
- Google Cloud Text-to-Speech
