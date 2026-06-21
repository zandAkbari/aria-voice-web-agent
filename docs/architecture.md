# Aria — Technical Architecture

## System Overview

Aria is a multi-agent voice-powered web accessibility system. It enables visually impaired users to browse the web using natural voice commands, powered by Google's Agent Development Kit (ADK) and a custom MCP browser-control server.

## Component Architecture

### 1. Frontend Layer (Browser)

**Technology**: Vanilla HTML/CSS/JS, Web Speech API

The frontend runs entirely in the user's browser and handles:
- **Speech-to-Text**: Uses the Web Speech API `SpeechRecognition` interface for real-time transcription. Supported in Chrome and Edge.
- **Audio Playback**: Plays MP3 audio from Google Cloud TTS via an `<audio>` element.
- **Fallback TTS**: Uses browser `SpeechSynthesis` when server TTS is unavailable.
- **WebSocket Client**: Maintains a persistent connection to the backend for real-time communication.

Accessibility design:
- WCAG 2.1 AA compliant (high contrast, large targets, focus indicators)
- `aria-live` regions for screen reader compatibility
- Keyboard navigation (Space to toggle microphone)
- Reduced motion and high contrast media query support

### 2. Backend Server

**Technology**: FastAPI, WebSockets, Python

The server (`main.py`) orchestrates the voice pipeline:
1. Receives text commands via WebSocket
2. Creates ADK sessions per user connection
3. Runs commands through the ADK Runner
4. Synthesizes responses to audio via Google Cloud TTS
5. Returns text + audio via WebSocket

### 3. Multi-Agent System

**Technology**: Google ADK (google-adk), Gemini 2.0 Flash

The agent system uses ADK's `Agent` class with `sub_agents` for automatic LLM-based routing:

```
AriaOrchestrator (root)
├── NavigatorAgent
│   Tools: navigate_to_url, search_web, get_links, go_back
├── ReaderAgent
│   Tools: read_page_content, get_page_structure
└── InteractorAgent
    Tools: click_element, fill_form_field, scroll_page
```

**Why LLM-based routing?** Voice commands are inherently ambiguous. "Show me what's on Wikipedia" could mean navigation or reading. The LLM orchestrator handles this naturally by interpreting intent from context.

### 4. MCP Browser Server

**Technology**: FastMCP (Python MCP SDK), Playwright

The MCP server exposes 9 browser automation tools through the Model Context Protocol:

- Uses **Playwright's Chromium** for reliable cross-platform browser control
- **Accessibility-first content extraction**: Prioritizes ARIA labels, semantic HTML (`<main>`, `<article>`), and landmark roles over CSS selectors
- **Content cleaning**: Strips navigation, ads, footers, and boilerplate from page content
- Runs as a **stdio subprocess** spawned by each agent's `McpToolset`

### 5. Security Layer

**Technology**: ADK `before_tool_callback` / `after_tool_callback`

Every MCP tool call passes through a 7-pillar security pipeline:

```
Tool Call → Rate Limit → URL Validation → Input Sanitization →
Sensitive Field Check → Scope Check → Consent Check → [Execute] → Audit Log
```

See `security/callbacks.py` for the complete implementation.

### 6. Agent Skills

**Technology**: SKILL.md files (Markdown with YAML frontmatter)

Three skills provide structured behavioral guidance to the agents:
- `web-navigation/SKILL.md` — When and how to navigate
- `content-reading/SKILL.md` — How to format content for voice
- `form-interaction/SKILL.md` — Safety rules for page interaction

## Data Flow

```
1. User speaks: "Go to Wikipedia"
2. Browser Web Speech API → "Go to Wikipedia" (text)
3. WebSocket → FastAPI server
4. ADK Runner → AriaOrchestrator
5. Orchestrator routes → NavigatorAgent (intent: navigation)
6. NavigatorAgent calls MCP tool: navigate_to_url("https://wikipedia.org")
7. Security callback: URL validated ✓
8. MCP server: Playwright navigates browser
9. Tool returns: "Navigated to: Wikipedia, the free encyclopedia"
10. NavigatorAgent crafts spoken response
11. Response → Google Cloud TTS → MP3 audio
12. WebSocket → Browser → Audio plays
13. User hears: "I've opened Wikipedia. It's the free encyclopedia..."
```

## Design Decisions

### Stdio vs HTTP MCP Transport
We use **stdio transport** where each agent spawns its own MCP server subprocess. While this means each agent gets its own browser instance (which could be a limitation), it provides:
- Simpler deployment (no separate server process)
- Better isolation between agent actions
- Easier debugging (each agent has its own logs)

For production, switching to `StreamableHTTPConnectionParams` would allow all agents to share a single browser instance.

### Gemini 2.0 Flash
Chosen for its fast response time (critical for voice UX) and cost-effectiveness. Voice interaction requires sub-second LLM responses to feel natural.

### Web Speech API for STT
Using the browser's built-in speech recognition avoids the need for:
- Server-side STT processing
- Additional API keys
- Audio streaming infrastructure

The tradeoff is Chrome/Edge-only support, which is acceptable for a competition demo.
