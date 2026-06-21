# Aria — Voice-Powered Web Accessibility Agent

> *Helping visually impaired users browse the web through voice, powered by AI agents.*

**Track**: Agents for Good | **Competition**: [AI Agents: Intensive Vibe Coding Capstone Project](https://kaggle.com/competitions/vibecoding-agents-capstone-project)

---

## The Problem

Over 2.2 billion people worldwide live with some form of visual impairment (WHO, 2023). While screen readers exist, they operate mechanically — reading raw DOM elements sequentially without understanding context, unable to summarize content, and requiring significant training to use effectively.

**The gap**: There is no tool that lets a visually impaired person simply *say* "Go to Wikipedia and tell me about the Eiffel Tower" and have an intelligent agent navigate there, extract the relevant content, and speak it back in natural, conversational language.

## The Solution

**Aria** is a voice-powered AI agent that acts as an intelligent web browsing companion for visually impaired users. Unlike traditional screen readers, Aria:

- **Understands intent**: "Find me today's weather" → searches, navigates, and summarizes
- **Speaks naturally**: Responses are conversational, not robotic DOM dumps
- **Is intelligent**: Summarizes long pages, skips ads/boilerplate, focuses on content
- **Is safe**: 7-pillar security layer prevents sensitive data exposure and destructive actions
- **Is hands-free**: Entirely voice-controlled — speak a command, hear the result

## Demo

🎥 **[Watch the Demo Video on YouTube](#)** *(link to be added)*

## Architecture

```
┌──────────────────────────────────────┐
│         User (Voice)                 │
│   Speaks commands / Hears responses  │
└───────────┬──────────┬───────────────┘
            │ STT      │ TTS Audio
┌───────────▼──────────▼───────────────┐
│     Web Frontend (Accessible UI)      │
│  Web Speech API (STT in browser)      │
│  Audio playback (Google Cloud TTS)    │
│  WebSocket real-time connection       │
└───────────────┬──────────────────────┘
                │ WebSocket (JSON)
┌───────────────▼──────────────────────┐
│      FastAPI + WebSocket Server       │
│  Session management per user          │
│  Google Cloud TTS synthesis           │
│  ADK Runner orchestration             │
└───────────────┬──────────────────────┘
                │
┌───────────────▼──────────────────────┐
│    Google ADK Multi-Agent System      │
│                                       │
│  AriaOrchestrator (root agent)        │
│    ├── NavigatorAgent                 │
│    │   (URLs, search, links, back)    │
│    ├── ReaderAgent                    │
│    │   (content, summaries, structure)│
│    └── InteractorAgent               │
│        (click, fill forms, scroll)    │
│                                       │
│  Security Layer (before_tool_callback)│
│  7-pillar security enforcement        │
└───────────────┬──────────────────────┘
                │ MCP Protocol (stdio)
┌───────────────▼──────────────────────┐
│     Browser MCP Server                │
│  9 tools via FastMCP + Playwright     │
│  Chromium browser automation          │
│  Accessibility-first content extract  │
└──────────────────────────────────────┘
```

### How It Works

1. **User speaks** a command into their microphone (e.g., "Go to Wikipedia")
2. **Web Speech API** in the browser transcribes speech to text
3. **WebSocket** sends the text to the FastAPI backend
4. **ADK Runner** processes the request through the AriaOrchestrator
5. **Orchestrator routes** to the appropriate sub-agent (Navigator, Reader, or Interactor)
6. **Sub-agent calls MCP tools** to control the Playwright browser
7. **Security callbacks** validate every tool call before execution
8. **Agent response** is sent back as text
9. **Google Cloud TTS** converts the response to natural speech audio
10. **Frontend plays** the audio — the user hears the result

## Course Concepts Demonstrated

| # | Concept | Where | Implementation |
|---|---------|-------|----------------|
| 1 | **Multi-Agent System (ADK)** | Code | AriaOrchestrator + 3 specialized sub-agents with LLM-based routing |
| 2 | **MCP Server** | Code | Custom 9-tool browser-control server using FastMCP + Playwright |
| 3 | **Security Features** | Code | 7-pillar security layer with before/after_tool_callbacks |
| 4 | **Agent Skills** | Code | 3 SKILL.md files for navigation, reading, and form interaction |
| 5 | **Deployability** | Code | Dockerfile + docker-compose.yml for containerized deployment |
| 6 | **Antigravity** | Video | Concepts and patterns from Google Antigravity applied throughout |

## Project Structure

```
aria-voice-web-agent/
├── README.md                         # This file
├── AGENTS.md                         # Agent development guidelines
├── agent.py                          # ADK entry point (root_agent)
├── main.py                           # FastAPI + WebSocket server
├── pyproject.toml                    # Python project config
├── Dockerfile                        # Container deployment
├── docker-compose.yml                # Multi-service orchestration
├── .env.example                      # Environment variables template
│
├── agents/                           # Google ADK multi-agent system
│   ├── orchestrator.py               # AriaOrchestrator (root agent)
│   ├── navigator.py                  # NavigatorAgent (web navigation)
│   ├── reader.py                     # ReaderAgent (content reading)
│   └── interactor.py                 # InteractorAgent (page interaction)
│
├── mcp_server/                       # Custom MCP browser server
│   ├── server.py                     # FastMCP with 9 browser tools
│   └── browser_manager.py            # Playwright browser lifecycle
│
├── security/                         # 7-pillar security layer
│   └── callbacks.py                  # before/after tool callbacks
│
├── voice/                            # Voice I/O pipeline
│   └── tts.py                        # Google Cloud TTS wrapper
│
├── frontend/                         # Accessible web UI
│   ├── index.html                    # WCAG 2.1 AA compliant interface
│   ├── style.css                     # High-contrast accessible styles
│   └── app.js                        # Web Speech API + WebSocket client
│
├── skills/                           # Agent Skills (SKILL.md)
│   ├── web-navigation/SKILL.md
│   ├── content-reading/SKILL.md
│   └── form-interaction/SKILL.md
│
└── tests/                            # Test suite
    ├── test_mcp_tools.py             # MCP tool unit tests
    └── test_security.py              # Security layer tests
```

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- Google Cloud account with:
  - Gemini API key ([Get one here](https://aistudio.google.com/apikey))
  - Text-to-Speech API enabled ([Enable here](https://console.cloud.google.com/apis/library/texttospeech.googleapis.com))
- Chrome or Edge browser (for Web Speech API)

### 1. Clone and Install

```bash
git clone https://github.com/YOUR_USERNAME/aria-voice-web-agent.git
cd aria-voice-web-agent

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Install Playwright browsers
playwright install chromium
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```
GOOGLE_API_KEY=your-gemini-api-key
GOOGLE_APPLICATION_CREDENTIALS=credentials/gcloud-tts.json
```

For Google Cloud TTS, place your service account JSON in `credentials/gcloud-tts.json`.

### 3. Run the Application

```bash
python main.py
```

Open **http://localhost:8080** in Chrome or Edge.

### 4. Run with Docker

```bash
docker-compose up --build
```

### 5. Test with ADK CLI

```bash
# Test the agent directly (text mode)
cd aria-voice-web-agent
adk run agent
```

## Security Implementation

Aria implements a **7-pillar security architecture** based on the Secure Vibe Coding Agent Framework (Day 4):

| Pillar | Protection | Implementation |
|--------|-----------|----------------|
| 1. URL Validation | Block dangerous URL schemes | Rejects `javascript:`, `data:`, `file:` URLs |
| 2. Input Sanitization | Prevent injection attacks | Blocks `<script>`, `eval()`, and XSS patterns |
| 3. Rate Limiting | Prevent abuse | Max 30 tool calls per minute per session |
| 4. Sensitive Data | Protect credentials | Blocks auto-fill on password/credit card/SSN fields |
| 5. Scope Limitation | Restrict admin access | Blocks interaction with admin panels |
| 6. Consent | Confirm destructive actions | Requires explicit confirmation for purchases/deletions |
| 7. Audit Logging | Full action trail | Logs all tool calls and results with timestamps |

All security checks run via ADK's `before_tool_callback` — every single MCP tool call passes through the security layer before execution.

## MCP Browser Tools

The custom MCP server exposes 9 accessibility-optimized browser tools:

| Tool | Description |
|------|-------------|
| `navigate_to_url` | Navigate to a URL, return page title |
| `search_web` | Search Google, return structured results |
| `read_page_content` | Extract main text, strip ads/nav/footer |
| `get_page_structure` | Get headings, ARIA landmarks, element counts |
| `click_element` | Click by visible text or ARIA label |
| `fill_form_field` | Fill by field label or placeholder |
| `scroll_page` | Scroll up/down with position reporting |
| `go_back` | Navigate back in browser history |
| `get_links` | List all links as numbered items |

Content extraction prioritizes accessibility: ARIA labels, semantic HTML (`<main>`, `<article>`, `<nav>`), and landmark roles are used instead of CSS selectors.

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run security tests only
pytest tests/test_security.py -v

# Run MCP tool tests only
pytest tests/test_mcp_tools.py -v
```

## Technical Decisions

| Decision | Choice | Reasoning |
|----------|--------|-----------|
| MCP Transport | stdio | Simplest integration with ADK; each agent manages its own connection |
| Agent Routing | LLM-based (`sub_agents`) | Voice commands are ambiguous; LLM routing handles edge cases better than rules |
| STT | Browser Web Speech API | Zero cost, zero latency, no API key needed |
| TTS | Google Cloud Neural2 | Higher quality than browser SpeechSynthesis; warm, clear voice |
| Browser | Playwright + Chromium | Most reliable cross-platform browser automation |
| Model | Gemini 2.0 Flash | Fast response time critical for voice UX; cost-effective |

## Accessibility Features

- **WCAG 2.1 AA compliant** frontend with high contrast (4.5:1+ ratio)
- **Skip navigation** link for keyboard users
- **`aria-live` regions** for dynamic content announcements
- **Large touch targets** (96px microphone button)
- **Keyboard accessible** (Space to toggle microphone)
- **Reduced motion** support via `prefers-reduced-motion`
- **High contrast mode** support via `prefers-contrast`
- **Screen reader compatible** with semantic HTML and ARIA attributes
- **Focus indicators** visible on all interactive elements

## License

MIT License

## Acknowledgments

- [Kaggle's 5-Day AI Agents: Intensive Vibe Coding Course with Google](https://www.kaggle.com/learn-guide/5-day-genai-intensive-course)
- [Google ADK (Agent Development Kit)](https://google.github.io/adk-docs/)
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- [Playwright](https://playwright.dev/)
- [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API)
