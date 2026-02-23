"""Browser microservice: headless Chromium via Playwright for web scraping."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from playwright.async_api import async_playwright
from pydantic import BaseModel

_playwright = None
_browser = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Launch Playwright browser on startup, close on shutdown."""
    global _playwright, _browser
    _playwright = await async_playwright().start()
    _browser = await _playwright.chromium.launch(headless=True)
    yield
    if _browser:
        await _browser.close()
    if _playwright:
        await _playwright.stop()


app = FastAPI(title="Browser Service", lifespan=lifespan)


class BrowseRequest(BaseModel):
    url: str
    wait_selector: str | None = None
    timeout: int = 30


class BrowseResponse(BaseModel):
    status: str
    text: str = ""
    title: str = ""
    url: str = ""
    message: str = ""


@app.get("/health")
async def health():
    return {"status": "healthy", "browser": _browser is not None}


@app.post("/browse", response_model=BrowseResponse)
async def browse(request: BrowseRequest):
    """Browse a URL and return the page text content."""
    if not _browser:
        return BrowseResponse(status="error", message="Browser not initialized")

    page = None
    try:
        page = await _browser.new_page()
        await page.goto(request.url, timeout=request.timeout * 1000, wait_until="domcontentloaded")

        if request.wait_selector:
            try:
                await page.wait_for_selector(request.wait_selector, timeout=10000)
            except Exception:
                pass  # Continue even if selector not found

        title = await page.title()
        text = await page.inner_text("body")

        # Truncate very large pages
        if len(text) > 10000:
            text = text[:10000] + "\n... [truncated]"

        return BrowseResponse(
            status="success",
            text=text,
            title=title,
            url=str(page.url),
        )

    except Exception as e:
        return BrowseResponse(
            status="error",
            url=request.url,
            message=str(e),
        )
    finally:
        if page:
            await page.close()
