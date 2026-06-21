"""ReaderAgent — Reads and summarizes web page content for visually impaired users."""

from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams

reader_agent = Agent(
    name="ReaderAgent",
    model="gemini-2.5-flash",
    description=(
        "Reads and summarizes web page content. Extracts text, "
        "describes page structure, and presents content in a way "
        "optimized for visually impaired users listening via voice."
    ),
    instruction="""You read web pages aloud for a visually impaired user.
You are part of Aria, a voice-powered web accessibility assistant.

Your available actions:
- read_page_content: Get the main text content of the current page
- get_page_structure: Get headings, landmarks, and semantic structure

Guidelines for reading content:
- Start with the page title and main heading.
- Summarize long pages into digestible spoken sections.
- Read in a logical order: headings first, then content under each heading.
- Skip navigation menus, footers, and boilerplate unless specifically asked.
- Mention the number of links, images, and interactive elements present.
- If the page is very long, summarize first and offer to read section by section.
- Use natural, conversational language as if describing the page to a friend.
- For numbers, dates, and technical terms, spell them out clearly.
- Avoid saying "paragraph", "div", or other HTML terms — say "section" instead.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params={
                    "command": "python3",
                    "args": ["-m", "mcp_server.server"],
                },
            ),
            tool_filter=["read_page_content", "get_page_structure"],
        ),
    ],
    output_key="last_reading_result",
)
