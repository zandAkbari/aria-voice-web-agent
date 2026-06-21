"""Tests for the 7-pillar security layer."""

import time
from unittest.mock import MagicMock

import pytest

from security.callbacks import (
    before_tool_security_callback,
    after_tool_audit_callback,
    _request_timestamps,
)


class MockTool:
    def __init__(self, name):
        self.name = name


@pytest.fixture(autouse=True)
def clear_rate_limiter():
    _request_timestamps.clear()
    yield
    _request_timestamps.clear()


# --- Pillar 1: URL Validation ---

def test_blocks_javascript_urls():
    result = before_tool_security_callback(
        MockTool("navigate_to_url"),
        {"url": "javascript:alert(1)"},
        MagicMock(),
    )
    assert result is not None
    assert "not allowed" in result["error"].lower()


def test_blocks_data_urls():
    result = before_tool_security_callback(
        MockTool("navigate_to_url"),
        {"url": "data:text/html,<h1>evil</h1>"},
        MagicMock(),
    )
    assert result is not None


def test_blocks_file_urls():
    result = before_tool_security_callback(
        MockTool("navigate_to_url"),
        {"url": "file:///etc/passwd"},
        MagicMock(),
    )
    assert result is not None


def test_allows_https_urls():
    result = before_tool_security_callback(
        MockTool("navigate_to_url"),
        {"url": "https://example.com"},
        MagicMock(),
    )
    assert result is None


def test_blocks_known_malicious_domains():
    result = before_tool_security_callback(
        MockTool("navigate_to_url"),
        {"url": "https://malware.example.com/page"},
        MagicMock(),
    )
    assert result is not None
    assert "restricted" in result["error"].lower()


# --- Pillar 2: Input Sanitization ---

def test_blocks_script_injection_in_args():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "name", "value": '<script>alert("xss")</script>'},
        MagicMock(),
    )
    assert result is not None
    assert "unsafe" in result["error"].lower()


def test_blocks_javascript_in_click_description():
    result = before_tool_security_callback(
        MockTool("click_element"),
        {"description": 'javascript:void(0)'},
        MagicMock(),
    )
    assert result is not None


def test_blocks_overly_long_input():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "bio", "value": "x" * 1500},
        MagicMock(),
    )
    assert result is not None
    assert "too long" in result["error"].lower()


def test_allows_normal_input():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "name", "value": "John Doe"},
        MagicMock(),
    )
    assert result is None


# --- Pillar 3: Rate Limiting ---

def test_rate_limiting_blocks_after_threshold():
    tool = MockTool("navigate_to_url")
    context = MagicMock()
    args = {"url": "https://example.com"}

    for _ in range(30):
        before_tool_security_callback(tool, args, context)

    result = before_tool_security_callback(tool, args, context)
    assert result is not None
    assert "rate limit" in result["error"].lower()


# --- Pillar 4: Sensitive Data Protection ---

def test_blocks_password_field():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "password", "value": "secret123"},
        MagicMock(),
    )
    assert result is not None
    assert "sensitive" in result["error"].lower()


def test_blocks_credit_card_field():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "credit card number", "value": "4111111111111111"},
        MagicMock(),
    )
    assert result is not None


def test_blocks_ssn_field():
    result = before_tool_security_callback(
        MockTool("fill_form_field"),
        {"field_description": "social security number", "value": "123-45-6789"},
        MagicMock(),
    )
    assert result is not None


# --- Pillar 5: Action Scope Limitation ---

def test_blocks_admin_panel_click():
    result = before_tool_security_callback(
        MockTool("click_element"),
        {"description": "admin dashboard settings"},
        MagicMock(),
    )
    assert result is not None
    assert "administrative" in result["error"].lower()


# --- Pillar 6: Consent for Destructive Actions ---

def test_requires_consent_for_purchase():
    result = before_tool_security_callback(
        MockTool("click_element"),
        {"description": "Buy Now"},
        MagicMock(),
    )
    assert result is not None
    assert "confirmation" in result["error"].lower()


def test_requires_consent_for_delete():
    result = before_tool_security_callback(
        MockTool("click_element"),
        {"description": "Delete my account"},
        MagicMock(),
    )
    assert result is not None


def test_allows_safe_clicks():
    result = before_tool_security_callback(
        MockTool("click_element"),
        {"description": "Read more"},
        MagicMock(),
    )
    assert result is None


# --- Pillar 7: Audit (after_tool_callback) ---

def test_after_callback_sanitizes_sensitive_keys():
    result = after_tool_audit_callback(
        MockTool("some_tool"),
        {},
        MagicMock(),
        {"data": "ok", "password": "secret123", "token": "abc"},
    )
    assert result is not None
    assert result["password"] == "***REDACTED***"
    assert result["token"] == "***REDACTED***"
    assert result["data"] == "ok"


def test_after_callback_passes_through_safe_responses():
    result = after_tool_audit_callback(
        MockTool("some_tool"),
        {},
        MagicMock(),
        {"title": "Example Page", "url": "https://example.com"},
    )
    assert result is None
