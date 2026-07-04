"""
Aria Browser MCP Server — Exposes 9 browser-control tools via the Model Context Protocol.

This server uses Playwright to automate a Chromium browser, providing tools for
navigation, content reading, and interaction optimized for visually impaired users.
The server extracts accessibility-focused content (ARIA labels, semantic HTML,
main content areas) rather than raw HTML.
"""

from mcp.server.fastmcp import FastMCP
from mcp_server.browser_manager import browser_manager

mcp = FastMCP(
    "aria-browser",
    instructions=(
        "Browser automation tools for the Aria accessibility agent. "
        "All tools operate on a shared Chromium browser instance. "
        "Content extraction prioritizes accessibility: ARIA labels, "
        "semantic structure, and main content areas."
    ),
)


@mcp.tool()
async def navigate_to_url(url: str) -> str:
    """Navigate the browser to a specific URL.

    Args:
        url: The full URL to navigate to (e.g., 'https://wikipedia.org')

    Returns:
        Page title and current URL after navigation.
    """
    page = await browser_manager.ensure_browser()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        return f"Navigated to: {title}\nURL: {page.url}"
    except Exception as e:
        return f"Navigation failed: {str(e)}"


@mcp.tool()
async def search_web(query: str) -> str:
    """Search the web using Google and return the results.

    Args:
        query: The search query text.

    Returns:
        Search results with titles, URLs, and snippets.
    """
    page = await browser_manager.ensure_browser()
    try:
        import urllib.parse
        search_url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)

        results = await page.evaluate("""() => {
            const results = [];
            let count = 0;

            // Strategy 1: find all links that contain an h3 (standard Google results)
            const allLinks = document.querySelectorAll('a');
            for (const a of allLinks) {
                if (count >= 10) break;
                const h3 = a.querySelector('h3');
                if (!h3) continue;
                const href = a.href;
                if (!href || href.includes('google.com/search') || href.startsWith('javascript:')) continue;

                // Find snippet: next sibling text or parent's sibling
                let snippet = '';
                let parent = a.closest('div');
                if (parent && parent.parentElement) {
                    const siblingDivs = parent.parentElement.querySelectorAll('div');
                    for (const div of siblingDivs) {
                        const text = div.innerText || '';
                        if (text.length > 40 && !div.querySelector('h3') && !div.querySelector('a[href]')) {
                            snippet = text.substring(0, 200);
                            break;
                        }
                    }
                }

                count++;
                results.push({
                    position: count,
                    title: h3.innerText.trim(),
                    url: href,
                    snippet: snippet
                });
            }

            // Strategy 2: fallback — extract all h3 elements and their closest links
            if (results.length === 0) {
                const h3s = document.querySelectorAll('h3');
                for (const h3 of h3s) {
                    if (count >= 10) break;
                    const link = h3.closest('a') || h3.querySelector('a') ||
                                 h3.parentElement?.querySelector('a');
                    if (!link) continue;
                    const href = link.href;
                    if (!href || href.includes('google.com/search')) continue;

                    count++;
                    results.push({
                        position: count,
                        title: h3.innerText.trim(),
                        url: href,
                        snippet: ''
                    });
                }
            }

            return results;
        }""")

        if not results:
            content = await page.evaluate("""() => {
                const text = document.body.innerText || '';
                return text.substring(0, 3000);
            }""")
            return f"Search results for '{query}':\n\n{content}"

        output = f"Search results for '{query}':\n\n"
        for r in results:
            output += f"{r['position']}. {r['title']}\n"
            output += f"   URL: {r['url']}\n"
            if r.get("snippet"):
                output += f"   {r['snippet']}\n"
            output += "\n"
        return output

    except Exception as e:
        return f"Search failed: {str(e)}"


@mcp.tool()
async def read_page_content() -> str:
    """Extract the main text content of the current page.

    Strips navigation, headers, footers, ads, and scripts.
    Focuses on the primary content area using semantic HTML detection.

    Returns:
        Clean text content of the page, limited to 8000 characters.
    """
    page = await browser_manager.get_page()
    try:
        content = await page.evaluate("""() => {
            // Clone body to avoid modifying the actual page
            const clone = document.body.cloneNode(true);

            // Remove non-content elements
            const removeSelectors = [
                'nav', 'header', 'footer', 'aside', 'script', 'style',
                'noscript', 'iframe', '[role="navigation"]', '[role="banner"]',
                '[role="contentinfo"]', '.ad', '.ads', '.advertisement',
                '#cookie-banner', '.cookie-notice', '.popup', '.modal',
                '[aria-hidden="true"]'
            ];
            for (const sel of removeSelectors) {
                clone.querySelectorAll(sel).forEach(el => el.remove());
            }

            // Try to find the main content area
            const mainContent = clone.querySelector(
                'main, [role="main"], article, .content, .post-content, ' +
                '.entry-content, .article-body, #content, #main'
            );

            const source = mainContent || clone;
            const text = source.innerText || source.textContent || '';

            // Clean up whitespace
            return text
                .replace(/\\t/g, ' ')
                .replace(/ +/g, ' ')
                .replace(/\\n{3,}/g, '\\n\\n')
                .trim()
                .substring(0, 8000);
        }""")

        title = await page.title()
        url = page.url

        if not content or len(content.strip()) < 10:
            return f"Page: {title} ({url})\n\nThis page appears to have very little readable text content."

        return f"Page: {title}\nURL: {url}\n\n{content}"

    except Exception as e:
        return f"Failed to read page content: {str(e)}"


@mcp.tool()
async def get_page_structure() -> str:
    """Get the semantic structure of the current page.

    Returns headings hierarchy, landmark regions, and interactive elements count.
    Useful for understanding page layout before reading or interacting.

    Returns:
        Structured outline of the page with headings, landmarks, and element counts.
    """
    page = await browser_manager.get_page()
    try:
        structure = await page.evaluate("""() => {
            const result = { headings: [], landmarks: [], stats: {} };

            // Collect headings
            const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
            headings.forEach(h => {
                const text = h.innerText.trim();
                if (text) {
                    result.headings.push({
                        level: parseInt(h.tagName[1]),
                        text: text.substring(0, 100)
                    });
                }
            });

            // Collect ARIA landmarks
            const landmarkRoles = ['banner', 'navigation', 'main', 'complementary',
                                   'contentinfo', 'search', 'form', 'region'];
            for (const role of landmarkRoles) {
                const els = document.querySelectorAll(`[role="${role}"]`);
                els.forEach(el => {
                    const label = el.getAttribute('aria-label') ||
                                  el.getAttribute('aria-labelledby') || '';
                    result.landmarks.push({ role, label: label.substring(0, 50) });
                });
            }
            // Also detect semantic elements as landmarks
            const mainEl = document.querySelector('main');
            if (mainEl && !result.landmarks.find(l => l.role === 'main')) {
                result.landmarks.push({ role: 'main', label: '' });
            }
            const navEls = document.querySelectorAll('nav');
            navEls.forEach(nav => {
                const label = nav.getAttribute('aria-label') || '';
                if (!result.landmarks.find(l => l.role === 'navigation' && l.label === label)) {
                    result.landmarks.push({ role: 'navigation', label });
                }
            });

            // Count interactive elements
            result.stats = {
                links: document.querySelectorAll('a[href]').length,
                buttons: document.querySelectorAll('button, [role="button"], input[type="submit"]').length,
                forms: document.querySelectorAll('form').length,
                inputs: document.querySelectorAll('input, textarea, select').length,
                images: document.querySelectorAll('img').length,
            };

            return result;
        }""")

        title = await page.title()
        output = f"Page Structure: {title}\n\n"

        if structure.get("headings"):
            output += "Headings:\n"
            for h in structure["headings"][:20]:
                indent = "  " * (h["level"] - 1)
                output += f"{indent}H{h['level']}: {h['text']}\n"
            output += "\n"

        if structure.get("landmarks"):
            output += "Page Regions:\n"
            for lm in structure["landmarks"]:
                label = f" ({lm['label']})" if lm.get("label") else ""
                output += f"  - {lm['role']}{label}\n"
            output += "\n"

        stats = structure.get("stats", {})
        output += "Page Elements:\n"
        output += f"  - {stats.get('links', 0)} links\n"
        output += f"  - {stats.get('buttons', 0)} buttons\n"
        output += f"  - {stats.get('forms', 0)} forms\n"
        output += f"  - {stats.get('inputs', 0)} input fields\n"
        output += f"  - {stats.get('images', 0)} images\n"

        return output

    except Exception as e:
        return f"Failed to get page structure: {str(e)}"


@mcp.tool()
async def click_element(description: str) -> str:
    """Click an interactive element on the page.

    Finds the element by matching visible text, ARIA label, placeholder,
    title, or alt text. Uses accessibility-first matching.

    Args:
        description: Natural language description of the element to click
                     (e.g., 'Search button', 'Login link', 'Submit')

    Returns:
        Confirmation of what was clicked and the result.
    """
    page = await browser_manager.get_page()
    try:
        # Try multiple accessible selectors in priority order
        selectors = [
            f'button:has-text("{description}")',
            f'a:has-text("{description}")',
            f'[role="button"]:has-text("{description}")',
            f'[role="link"]:has-text("{description}")',
            f'input[type="submit"][value="{description}" i]',
            f'[aria-label="{description}" i]',
            f'[title="{description}" i]',
            f':has-text("{description}")',
        ]

        for selector in selectors:
            try:
                element = page.locator(selector).first
                if await element.is_visible(timeout=1000):
                    tag = await element.evaluate("el => el.tagName.toLowerCase()")
                    text = await element.evaluate(
                        "el => el.innerText || el.value || el.getAttribute('aria-label') || ''"
                    )
                    await element.click(timeout=5000)
                    await page.wait_for_load_state("domcontentloaded", timeout=10000)

                    new_title = await page.title()
                    new_url = page.url

                    return (
                        f"Clicked: {tag} element with text '{text.strip()[:50]}'\n"
                        f"Current page: {new_title}\n"
                        f"URL: {new_url}"
                    )
            except Exception:
                continue

        # Fallback: try text-based search across all clickable elements
        found = await page.evaluate("""(desc) => {
            const clickable = document.querySelectorAll(
                'a, button, [role="button"], [role="link"], ' +
                'input[type="submit"], input[type="button"], [onclick], [tabindex]'
            );
            const descLower = desc.toLowerCase();
            for (const el of clickable) {
                const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').toLowerCase();
                if (text.includes(descLower)) {
                    return {
                        tag: el.tagName.toLowerCase(),
                        text: (el.innerText || el.value || '').substring(0, 50),
                        index: Array.from(clickable).indexOf(el)
                    };
                }
            }
            return null;
        }""", description)

        if found:
            await page.evaluate("""(desc) => {
                const clickable = document.querySelectorAll(
                    'a, button, [role="button"], [role="link"], ' +
                    'input[type="submit"], input[type="button"], [onclick], [tabindex]'
                );
                const descLower = desc.toLowerCase();
                for (const el of clickable) {
                    const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').toLowerCase();
                    if (text.includes(descLower)) {
                        el.click();
                        break;
                    }
                }
            }""", description)
            await page.wait_for_load_state("domcontentloaded", timeout=10000)
            new_title = await page.title()
            return (
                f"Clicked: {found['tag']} with text '{found['text']}'\n"
                f"Current page: {new_title}\nURL: {page.url}"
            )

        return f"Could not find a clickable element matching '{description}'. Try using get_page_structure or get_links to see available elements."

    except Exception as e:
        return f"Click failed: {str(e)}"


@mcp.tool()
async def fill_form_field(field_description: str, value: str) -> str:
    """Fill a form field with the given value.

    Finds the field by matching its label, placeholder, ARIA label, or name.

    Args:
        field_description: Description of the field (e.g., 'Email address',
                          'Search box', 'First name')
        value: The text value to enter into the field.

    Returns:
        Confirmation of what field was filled and with what value.
    """
    page = await browser_manager.get_page()
    try:
        # Try label-based matching first (most accessible)
        selectors = [
            f'input[placeholder="{field_description}" i]',
            f'textarea[placeholder="{field_description}" i]',
            f'[aria-label="{field_description}" i]',
            f'input[name="{field_description}" i]',
            f'textarea[name="{field_description}" i]',
        ]

        for selector in selectors:
            try:
                element = page.locator(selector).first
                if await element.is_visible(timeout=1000):
                    await element.clear()
                    await element.fill(value)
                    field_type = await element.evaluate(
                        "el => el.type || el.tagName.toLowerCase()"
                    )
                    return (
                        f"Filled {field_type} field '{field_description}' "
                        f"with value: '{value}'"
                    )
            except Exception:
                continue

        # Try matching via associated label text
        filled = await page.evaluate("""(args) => {
            const [desc, val] = args;
            const descLower = desc.toLowerCase();

            // Find by label text
            const labels = document.querySelectorAll('label');
            for (const label of labels) {
                if (label.innerText.toLowerCase().includes(descLower)) {
                    const forId = label.getAttribute('for');
                    let input = forId ? document.getElementById(forId) : null;
                    if (!input) {
                        input = label.querySelector('input, textarea, select');
                    }
                    if (input) {
                        input.focus();
                        input.value = val;
                        input.dispatchEvent(new Event('input', { bubbles: true }));
                        input.dispatchEvent(new Event('change', { bubbles: true }));
                        return {
                            tag: input.tagName.toLowerCase(),
                            type: input.type || 'text',
                            label: label.innerText.trim().substring(0, 50)
                        };
                    }
                }
            }

            // Find by placeholder across all inputs
            const inputs = document.querySelectorAll('input, textarea');
            for (const input of inputs) {
                const placeholder = (input.placeholder || '').toLowerCase();
                const ariaLabel = (input.getAttribute('aria-label') || '').toLowerCase();
                if (placeholder.includes(descLower) || ariaLabel.includes(descLower)) {
                    input.focus();
                    input.value = val;
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                    return {
                        tag: input.tagName.toLowerCase(),
                        type: input.type || 'text',
                        label: placeholder || ariaLabel
                    };
                }
            }

            return null;
        }""", [field_description, value])

        if filled:
            return (
                f"Filled {filled['type']} field '{filled['label']}' "
                f"with value: '{value}'"
            )

        return (
            f"Could not find a form field matching '{field_description}'. "
            "Try using get_page_structure to see available input fields."
        )

    except Exception as e:
        return f"Failed to fill form field: {str(e)}"


@mcp.tool()
async def scroll_page(direction: str = "down", amount: int = 500) -> str:
    """Scroll the page up or down.

    Args:
        direction: Scroll direction — 'up' or 'down' (default: 'down')
        amount: Pixels to scroll (default: 500)

    Returns:
        Current scroll position and whether more content is available.
    """
    page = await browser_manager.get_page()
    try:
        pixels = amount if direction.lower() == "down" else -amount
        scroll_info = await page.evaluate(f"""() => {{
            window.scrollBy(0, {pixels});
            return {{
                scrollTop: window.scrollY,
                scrollHeight: document.documentElement.scrollHeight,
                clientHeight: window.innerHeight,
                atTop: window.scrollY <= 0,
                atBottom: window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 10
            }};
        }}""")

        position = "top" if scroll_info["atTop"] else ("bottom" if scroll_info["atBottom"] else "middle")
        pct = round(
            (scroll_info["scrollTop"] / max(1, scroll_info["scrollHeight"] - scroll_info["clientHeight"])) * 100
        )
        return (
            f"Scrolled {direction}. Position: {position} of page ({pct}% through). "
            f"{'No more content below.' if scroll_info['atBottom'] else 'More content available below.'}"
        )

    except Exception as e:
        return f"Scroll failed: {str(e)}"


@mcp.tool()
async def go_back() -> str:
    """Navigate back to the previous page in browser history.

    Returns:
        New page title and URL after going back.
    """
    page = await browser_manager.get_page()
    try:
        await page.go_back(wait_until="domcontentloaded", timeout=15000)
        title = await page.title()
        return f"Went back to: {title}\nURL: {page.url}"
    except Exception as e:
        return f"Could not go back: {str(e)}"


@mcp.tool()
async def get_links() -> str:
    """Get all links on the current page with their visible text and URLs.

    Returns a numbered list of links, useful for the user to choose which to follow.

    Returns:
        Numbered list of links with text and URL, limited to 30 links.
    """
    page = await browser_manager.get_page()
    try:
        links = await page.evaluate("""() => {
            const anchors = document.querySelectorAll('a[href]');
            const seen = new Set();
            const results = [];

            for (const a of anchors) {
                const text = (a.innerText || a.getAttribute('aria-label') || '').trim();
                const href = a.href;

                if (!text || text.length < 2 || seen.has(href)) continue;
                if (href.startsWith('javascript:') || href.startsWith('#')) continue;

                seen.add(href);
                results.push({
                    text: text.substring(0, 80),
                    url: href
                });

                if (results.length >= 30) break;
            }
            return results;
        }""")

        if not links:
            return "No links found on this page."

        output = f"Links on this page ({len(links)} shown):\n\n"
        for i, link in enumerate(links, 1):
            output += f"{i}. {link['text']}\n   {link['url']}\n\n"

        return output

    except Exception as e:
        return f"Failed to get links: {str(e)}"


async def cleanup():
    await browser_manager.close()


if __name__ == "__main__":
    import atexit
    import asyncio

    def _cleanup():
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(cleanup())
            else:
                loop.run_until_complete(cleanup())
        except Exception:
            pass

    atexit.register(_cleanup)
    mcp.run(transport="stdio")
