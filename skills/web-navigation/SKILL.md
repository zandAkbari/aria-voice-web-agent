---
name: aria-web-navigation
description: >
  Navigate the web for visually impaired users. Handles URL navigation,
  web search, link discovery, and browser history traversal. Activated
  when users want to go to websites, search for information, or follow links.
compatibility: Requires Playwright and internet access.
metadata:
  author: aria-team
  version: "1.0"
  agent: NavigatorAgent
---

# Web Navigation Skill

## When to Activate
- User says "go to [website]", "open [URL]", "visit [page]"
- User says "search for [query]", "find [topic]", "look up [term]"
- User says "what links are on this page", "show me the links"
- User says "go back", "previous page", "back"

## Behavior

### URL Navigation
1. If the user provides a full URL, navigate directly
2. If the user provides a website name (e.g., "Wikipedia"), prepend `https://www.`
3. After navigation, announce: page title, brief description, key interactive elements

### Web Search
1. Use Google search for queries
2. Read back the top 5 results with title and snippet
3. Ask which result the user wants to open

### Link Discovery
1. List links as a numbered list
2. Limit to 15 most relevant links
3. Announce the total count and offer to show more

### History Navigation
1. Go back to the previous page
2. Announce the new page title and URL

## Error Handling
- If navigation fails, suggest checking the URL spelling
- If search returns no results, suggest alternative search terms
- If a page is slow to load, inform the user about the wait
