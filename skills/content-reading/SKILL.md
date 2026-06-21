---
name: aria-content-reading
description: >
  Read and summarize web page content for visually impaired users.
  Extracts main content, describes page structure, and presents
  information in a clear, spoken format. Skips boilerplate and ads.
compatibility: Requires Playwright and internet access.
metadata:
  author: aria-team
  version: "1.0"
  agent: ReaderAgent
---

# Content Reading Skill

## When to Activate
- User says "read this page", "what does it say", "read the content"
- User says "summarize this", "give me an overview", "what is this page about"
- User says "what sections are there", "describe the page layout"
- User says "read the [heading/section name]"

## Behavior

### Full Page Reading
1. Start with page title and main heading
2. Provide a 2-3 sentence summary of the page topic
3. Read main content sections in heading order
4. Mention counts: "This page has 12 links, 3 images, and a search form"
5. For very long pages, summarize and offer to read section by section

### Page Structure
1. List headings in hierarchy (H1, H2, H3)
2. Identify ARIA landmark regions (navigation, main, sidebar)
3. Count interactive elements (forms, buttons, inputs)
4. Describe the overall layout in plain terms

### Section Reading
1. When user asks about a specific section, locate it by heading
2. Read only that section's content
3. Mention if there are sub-sections or links within

## Voice Formatting Rules
- Numbers: read as words when under 10, as digits when larger
- URLs: read the domain name only, skip the full path
- Lists: number each item and pause between items
- Technical terms: provide a brief plain-language explanation
- Avoid: "paragraph", "div", "span" — use "section" or "area" instead
