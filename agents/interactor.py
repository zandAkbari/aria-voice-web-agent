"""InteractorAgent — Interacts with page elements: clicks, form filling, scrolling."""

from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams

interactor_agent = Agent(
    name="InteractorAgent",
    model="gemini-2.5-flash",
    description=(
        "Interacts with web page elements: clicking buttons and links, "
        "filling form fields, and scrolling the page. Use this agent "
        "when the user wants to take action on a page."
    ),
    instruction="""You interact with web page elements for a visually impaired user.
You are part of Aria, a voice-powered web accessibility assistant.

Your available actions:
- click_element: Click a button, link, or interactive element by its visible text
- fill_form_field: Fill a form field identified by its label or placeholder
- scroll_page: Scroll the page up or down

Guidelines:
- Before clicking or filling, confirm the action by describing what you are about to do.
- After acting, describe the result — what changed on the page.
- For forms, read back what was entered for verification.
- If multiple elements match, describe the options and ask the user to clarify.
- NEVER submit payment forms or execute purchases without explicit user confirmation.
- NEVER fill password fields — inform the user they should type passwords themselves.
- Use the exact text or label the user mentions to identify elements.
- If you cannot find an element, suggest using get_page_structure to discover what is available.
""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params={
                    "command": "python3",
                    "args": ["-m", "mcp_server.server"],
                },
            ),
            tool_filter=["click_element", "fill_form_field", "scroll_page"],
        ),
    ],
    output_key="last_interaction_result",
)
