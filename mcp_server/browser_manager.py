"""Manages a single Playwright browser instance shared across all MCP tool calls."""

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
import os
import asyncio


class BrowserManager:
    """Singleton browser manager that maintains one Chromium instance and active page."""

    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self._lock = asyncio.Lock()

    async def ensure_browser(self) -> Page:
        async with self._lock:
            if self._browser is None or not self._browser.is_connected():
                if self._playwright is None:
                    self._playwright = await async_playwright().start()

                headless = os.getenv("BROWSER_HEADLESS", "true").lower() == "true"
                self._browser = await self._playwright.chromium.launch(
                    headless=headless,
                    args=[
                        "--no-sandbox",
                        "--disable-blink-features=AutomationControlled",
                    ],
                )
                self._context = await self._browser.new_context(
                    viewport={"width": 1280, "height": 720},
                    user_agent=(
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                )
                self._page = await self._context.new_page()

            return self._page

    async def get_page(self) -> Page:
        if self._page is None:
            return await self.ensure_browser()
        return self._page

    async def close(self):
        async with self._lock:
            if self._context:
                await self._context.close()
                self._context = None
            if self._browser:
                await self._browser.close()
                self._browser = None
            if self._playwright:
                await self._playwright.stop()
                self._playwright = None
            self._page = None


browser_manager = BrowserManager()
