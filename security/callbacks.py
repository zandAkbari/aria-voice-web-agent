"""
7-Pillar Security Layer for the Aria Web Accessibility Agent.

Implements before_tool_callback and after_tool_callback following the
Secure Vibe Coding Agent Framework (Day 4). Each pillar addresses a
specific threat vector in the agentic browser automation context.

Pillars:
1. URL Validation & Scheme Restriction
2. Input Sanitization (anti-injection)
3. Rate Limiting (abuse prevention)
4. Sensitive Data Protection (password/financial field blocking)
5. Action Scope Limitation (admin area restriction)
6. Consent for Destructive Actions (purchase/delete confirmation)
7. Audit Logging (full action trail)
"""

import logging
import time
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger("aria.security")

DANGEROUS_SCHEMES = {"javascript", "data", "file", "ftp", "blob", "vbscript"}

BLOCKED_DOMAINS = [
    "malware.example.com",
    "phishing.example.com",
]

SENSITIVE_FIELD_PATTERNS = [
    "password", "passwd", "pwd", "secret",
    "credit card", "credit_card", "credit-card", "creditcard",
    "card number", "card_number", "card-number",
    "cvv", "cvc", "ccv",
    "ssn", "social security", "social_security", "social-security",
    "bank account", "bank_account", "bank-account",
    "routing number", "routing_number",
    "pin",
]

DESTRUCTIVE_KEYWORDS = [
    "delete", "remove", "purchase", "buy", "pay",
    "submit payment", "confirm order", "place order",
    "checkout", "subscribe", "unsubscribe",
    "close account", "deactivate",
]

MAX_REQUESTS_PER_MINUTE = 30
MAX_INPUT_LENGTH = 1000

_request_timestamps: list[float] = []


def _is_url_safe(url: str) -> tuple[bool, str]:
    """Validate a URL against security rules."""
    url_lower = url.strip().lower()

    for scheme in DANGEROUS_SCHEMES:
        if url_lower.startswith(f"{scheme}:"):
            return False, f"Blocked: '{scheme}:' URLs are not allowed for security."

    try:
        parsed = urlparse(url)
        if parsed.hostname:
            for blocked in BLOCKED_DOMAINS:
                if blocked in parsed.hostname:
                    return False, f"Blocked: Access to '{blocked}' is restricted for safety."
    except Exception:
        pass

    return True, ""


def _check_injection(value: str) -> tuple[bool, str]:
    """Check for script injection attempts in input values."""
    if not isinstance(value, str):
        return True, ""

    dangerous_patterns = [
        "<script", "</script", "javascript:", "onerror=", "onload=",
        "onclick=", "eval(", "document.cookie", "window.location",
    ]
    value_lower = value.lower()
    for pattern in dangerous_patterns:
        if pattern in value_lower:
            return False, f"Blocked: Input contains potentially unsafe content ('{pattern}')."

    return True, ""


def _check_rate_limit() -> tuple[bool, str]:
    """Enforce rate limiting on tool calls."""
    now = time.time()
    _request_timestamps.append(now)
    # Prune entries older than 60 seconds
    while _request_timestamps and _request_timestamps[0] < now - 60:
        _request_timestamps.pop(0)

    if len(_request_timestamps) > MAX_REQUESTS_PER_MINUTE:
        return False, "Rate limit exceeded. Please wait a moment before the next action."

    return True, ""


def before_tool_security_callback(
    tool, args, tool_context
) -> Optional[dict]:
    """7-pillar security enforcement before every MCP tool call.

    Returns None to allow the call, or a dict with 'error' to block it.
    """
    tool_name = tool.name if hasattr(tool, "name") else str(tool)
    tool_args = args if isinstance(args, dict) else {}

    # --- PILLAR 7: Audit Logging (log the attempt) ---
    logger.info(f"TOOL_CALL: {tool_name} | args={tool_args}")

    # --- PILLAR 3: Rate Limiting ---
    ok, msg = _check_rate_limit()
    if not ok:
        logger.warning(f"RATE_LIMITED: {tool_name}")
        return {"error": msg}

    # --- PILLAR 1: URL Validation ---
    if tool_name in ("navigate_to_url", "search_web"):
        url = tool_args.get("url", tool_args.get("query", ""))
        if tool_name == "navigate_to_url" and isinstance(url, str):
            ok, msg = _is_url_safe(url)
            if not ok:
                logger.warning(f"URL_BLOCKED: {url} | {msg}")
                return {"error": msg}

    # --- PILLAR 2: Input Sanitization ---
    for key, value in tool_args.items():
        if isinstance(value, str):
            ok, msg = _check_injection(value)
            if not ok:
                logger.warning(f"INJECTION_BLOCKED: {tool_name}.{key}")
                return {"error": msg}

            if len(value) > MAX_INPUT_LENGTH:
                logger.warning(f"INPUT_TOO_LONG: {tool_name}.{key} ({len(value)} chars)")
                return {"error": f"Input for '{key}' is too long (max {MAX_INPUT_LENGTH} characters)."}

    # --- PILLAR 4: Sensitive Data Protection ---
    if tool_name == "fill_form_field":
        field_desc = tool_args.get("field_description", "").lower()
        for pattern in SENSITIVE_FIELD_PATTERNS:
            if pattern in field_desc:
                logger.warning(f"SENSITIVE_FIELD_BLOCKED: {field_desc}")
                return {
                    "error": (
                        f"For your safety, Aria cannot automatically fill "
                        f"sensitive fields like '{pattern}'. "
                        f"Please enter this information directly in your browser."
                    )
                }

    # --- PILLAR 5: Action Scope Limitation ---
    if tool_name == "click_element":
        desc = tool_args.get("description", "").lower()
        admin_patterns = ["admin", "dashboard settings", "delete account", "root"]
        for pattern in admin_patterns:
            if pattern in desc:
                logger.warning(f"ADMIN_ACTION_BLOCKED: {desc}")
                return {"error": f"Aria cannot interact with administrative controls ('{pattern}')."}

    # --- PILLAR 6: Consent for Destructive Actions ---
    if tool_name in ("click_element", "fill_form_field"):
        desc = tool_args.get("description", tool_args.get("field_description", "")).lower()
        for keyword in DESTRUCTIVE_KEYWORDS:
            if keyword in desc:
                logger.info(f"CONSENT_REQUIRED: {keyword} in {tool_name}")
                return {
                    "error": (
                        f"This action involves '{keyword}' and requires your "
                        f"explicit confirmation. Please say 'yes, proceed with {keyword}' "
                        f"to continue."
                    )
                }

    return None


def after_tool_audit_callback(
    tool, args, tool_context, tool_response
) -> Optional[dict]:
    """Post-execution audit logging and response sanitization."""
    tool_name = tool.name if hasattr(tool, "name") else str(tool)

    response_preview = str(tool_response)[:200] if tool_response else "None"
    logger.info(f"TOOL_RESULT: {tool_name} | result={response_preview}")

    # Sanitize: strip any accidentally leaked sensitive data from responses
    if isinstance(tool_response, dict):
        sensitive_keys = {"password", "token", "secret", "api_key", "access_token", "refresh_token"}
        sanitized = {
            k: ("***REDACTED***" if k.lower() in sensitive_keys else v)
            for k, v in tool_response.items()
        }
        if any(k.lower() in sensitive_keys for k in tool_response):
            logger.warning(f"RESPONSE_SANITIZED: Redacted sensitive keys from {tool_name}")
            return sanitized

    return None
