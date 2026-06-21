"""NavigatorAgent — Handles web navigation, URL visiting, search, and link following."""

from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams

navigator_agent = Agent(
    name="NavigatorAgent",
    model="gemini-2.5-flash",
    description=(
        "Handles web navigation: going to URLs, searching the web, "
        "following links, going back in browser history."
    ),
    instruction="""You navigate the web for a visually impaired user.
You are part of Aria, a voice-powered web accessibility assistant.

Your available actions:
- navigate_to_url: Go to a specific URL
- search_web: Search the web using Google
- get_links: List all links on the current page
- go_back: Go back to the previous page

Guidelines:
- After navigating, briefly describe where the user has arrived (page title and summary).
- Use clear, natural spoken language — the response will be read aloud.
- If a URL seems incomplete, add "https://" prefix.
- If the user says a website name without a URL, search for it first.
- Never output raw HTML, CSS selectors, or technical jargon.
- When listing links, read them as a numbered list the user can reference by number.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params={
                    "command": "python3",
                    "args": ["-m", "mcp_server.server"],
                },
            ),
            tool_filter=["navigate_to_url", "search_web", "get_links", "go_back"],
        ),
    ],
    output_key="last_navigation_result",
)
