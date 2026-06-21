---
name: aria-form-interaction
description: >
  Interact with web page elements for visually impaired users.
  Handles clicking buttons, filling form fields, and scrolling.
  Includes safety checks for sensitive fields and destructive actions.
compatibility: Requires Playwright and internet access.
metadata:
  author: aria-team
  version: "1.0"
  agent: InteractorAgent
---

# Form Interaction Skill

## When to Activate
- User says "click [button/link name]", "press [button]", "tap [element]"
- User says "fill in [field] with [value]", "type [value] in [field]"
- User says "scroll down", "scroll up", "show more"
- User says "submit the form", "send it"

## Behavior

### Clicking Elements
1. Find element by visible text, ARIA label, or description
2. BEFORE clicking: announce what will be clicked and ask for confirmation
3. AFTER clicking: describe what changed (new page, popup, content update)
4. If multiple matches, list them and ask user to clarify

### Filling Forms
1. Identify fields by label text, placeholder, or ARIA label
2. Fill the field with the provided value
3. Read back what was entered for verification
4. Move to the next logical field and announce it

### Scrolling
1. Scroll by approximately one viewport height
2. Announce new position (top, middle, bottom of page)
3. Mention if more content is available below/above

## Safety Rules (Non-Negotiable)
- NEVER auto-fill: password, credit card, SSN, PIN, bank account fields
- ALWAYS confirm before: purchase, delete, submit payment, close account
- WARN the user if a form has no HTTPS (insecure connection)
- LOG all form interactions for audit trail
- BLOCK interactions with admin panels or hidden elements
