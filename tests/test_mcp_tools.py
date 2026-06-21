"""Tests for the MCP browser tools."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_page():
    """Create a mock Playwright page."""
    page = AsyncMock()
    page.url = "https://example.com"
    page.title = AsyncMock(return_value="Example Domain")
    page.goto = AsyncMock()
    page.go_back = AsyncMock()
    page.evaluate = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    return page


@pytest.fixture
def mock_browser_manager(mock_page):
    """Mock the browser manager to return our mock page."""
    with patch("mcp_server.server.browser_manager") as mock_bm:
        mock_bm.ensure_browser = AsyncMock(return_value=mock_page)
        mock_bm.get_page = AsyncMock(return_value=mock_page)
        yield mock_bm


@pytest.mark.asyncio
async def test_navigate_to_url(mock_browser_manager, mock_page):
    from mcp_server.server import navigate_to_url

    result = await navigate_to_url("https://example.com")
    assert "Example Domain" in result
    mock_page.goto.assert_called_once()


@pytest.mark.asyncio
async def test_navigate_to_url_failure(mock_browser_manager, mock_page):
    from mcp_server.server import navigate_to_url

    mock_page.goto.side_effect = Exception("Timeout")
    result = await navigate_to_url("https://unreachable.example.com")
    assert "failed" in result.lower()


@pytest.mark.asyncio
async def test_read_page_content(mock_browser_manager, mock_page):
    from mcp_server.server import read_page_content

    mock_page.evaluate.return_value = "This is the main content of the page."
    result = await read_page_content()
    assert "main content" in result
    assert "Example Domain" in result


@pytest.mark.asyncio
async def test_read_page_content_empty(mock_browser_manager, mock_page):
    from mcp_server.server import read_page_content

    mock_page.evaluate.return_value = ""
    result = await read_page_content()
    assert "little readable text" in result.lower()


@pytest.mark.asyncio
async def test_get_page_structure(mock_browser_manager, mock_page):
    from mcp_server.server import get_page_structure

    mock_page.evaluate.return_value = {
        "headings": [
            {"level": 1, "text": "Welcome"},
            {"level": 2, "text": "About Us"},
        ],
        "landmarks": [
            {"role": "main", "label": ""},
            {"role": "navigation", "label": "Primary"},
        ],
        "stats": {
            "links": 15,
            "buttons": 3,
            "forms": 1,
            "inputs": 4,
            "images": 7,
        },
    }

    result = await get_page_structure()
    assert "Welcome" in result
    assert "About Us" in result
    assert "15 links" in result
    assert "navigation" in result


@pytest.mark.asyncio
async def test_scroll_page_down(mock_browser_manager, mock_page):
    from mcp_server.server import scroll_page

    mock_page.evaluate.return_value = {
        "scrollTop": 500,
        "scrollHeight": 2000,
        "clientHeight": 720,
        "atTop": False,
        "atBottom": False,
    }

    result = await scroll_page("down", 500)
    assert "scrolled down" in result.lower()
    assert "more content available" in result.lower()


@pytest.mark.asyncio
async def test_scroll_page_at_bottom(mock_browser_manager, mock_page):
    from mcp_server.server import scroll_page

    mock_page.evaluate.return_value = {
        "scrollTop": 1280,
        "scrollHeight": 2000,
        "clientHeight": 720,
        "atTop": False,
        "atBottom": True,
    }

    result = await scroll_page("down", 500)
    assert "no more content" in result.lower()


@pytest.mark.asyncio
async def test_go_back(mock_browser_manager, mock_page):
    from mcp_server.server import go_back

    result = await go_back()
    assert "went back" in result.lower()
    mock_page.go_back.assert_called_once()


@pytest.mark.asyncio
async def test_get_links(mock_browser_manager, mock_page):
    from mcp_server.server import get_links

    mock_page.evaluate.return_value = [
        {"text": "Home", "url": "https://example.com/"},
        {"text": "About", "url": "https://example.com/about"},
        {"text": "Contact", "url": "https://example.com/contact"},
    ]

    result = await get_links()
    assert "Home" in result
    assert "About" in result
    assert "Contact" in result
    assert "3" in result


@pytest.mark.asyncio
async def test_get_links_empty(mock_browser_manager, mock_page):
    from mcp_server.server import get_links

    mock_page.evaluate.return_value = []
    result = await get_links()
    assert "no links" in result.lower()


@pytest.mark.asyncio
async def test_search_web(mock_browser_manager, mock_page):
    from mcp_server.server import search_web

    mock_page.evaluate.return_value = [
        {
            "position": 1,
            "title": "Python Official Site",
            "url": "https://python.org",
            "snippet": "The official home of the Python Programming Language.",
        },
    ]

    result = await search_web("python programming")
    assert "Python Official Site" in result
    mock_page.goto.assert_called_once()
