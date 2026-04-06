import random
import requests
import asyncio
import cloudscraper
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from typing import Callable, Optional
from src.config.settings import get_env
from src.logger import get_logger

_log = get_logger(__name__)

try:
    from playwright_recaptcha import recaptchav2, recaptchav3

    RECAPTCHA_AVAILABLE = True
except ImportError:
    RECAPTCHA_AVAILABLE = False

try:
    from DrissionPage import ChromiumPage, ChromiumOptions
    from src.tools.recaptcha_solver import DrissionRecaptchaSolver

    DRISSION_AVAILABLE = True
except ImportError:
    DRISSION_AVAILABLE = False


class PlaywrightClient:
    def __init__(self, user_agent_filter: Optional[Callable[[list], list]] = None):
        self.settings = get_env()
        self.user_agents_url = self.settings.USER_AGENTS_URL
        self.user_agent_filter = user_agent_filter
        self.user_agent = self._get_random_user_agent()

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    def _get_random_user_agent(self):
        agents = []

        # Try to fetch from URL, fallback to modern user agents
        try:
            response = requests.get(
                self.user_agents_url, timeout=self.settings.REQUEST_TIMEOUT
            )
            agents = [a.strip() for a in response.text.splitlines() if a.strip()]
            _log.debug("Fetched %d user agents from URL", len(agents))
        except Exception as exc:
            _log.warning(
                "Failed to fetch user agents from URL: %s, using fallback", exc
            )
            agents = list(self.settings.MODERN_USER_AGENTS)

        # Apply filter if provided
        if self.user_agent_filter:
            filtered_agents = self.user_agent_filter(agents)
            _log.debug(
                "User agents filtered: %d → %d agents",
                len(agents),
                len(filtered_agents),
            )
            agents = filtered_agents if filtered_agents else agents

        if not agents:
            agents = list(self.settings.MODERN_USER_AGENTS)

        return random.choice(agents)

    async def start(self, headless=None):
        if headless is None:
            headless = self.settings.HEADLESS

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=headless)

        self.context = await self.browser.new_context(user_agent=self.user_agent)

        self.page = await self.context.new_page()

    async def goto(self, url):
        await self.page.goto(
            url,
            timeout=self.settings.BROWSER_TIMEOUT,
            wait_until=self.settings.NAVIGATION_WAIT_UNTIL,
        )

    async def _detect_recaptcha(self):
        try:
            v3_element = await self.page.query_selector(
                '[data-sitekey][class*="recaptcha"]'
            )
            if v3_element:
                return "v3"

            v2_element = await self.page.query_selector('iframe[src*="recaptcha"]')
            if v2_element:
                return "v2"

            return None
        except Exception:
            return None

    async def _solve_recaptcha_v3(self, retries=2):
        if not RECAPTCHA_AVAILABLE:
            return None
        for attempt in range(retries):
            try:
                async with recaptchav3.AsyncSolver(self.page) as solver:
                    token = await solver.solve_recaptcha()
                    if token:
                        return token
            except Exception:
                if attempt == retries - 1:
                    return None
                await asyncio.sleep(1)
        return None

    async def _solve_recaptcha_v2(self, retries=2, image_challenge=False):
        if not RECAPTCHA_AVAILABLE:
            return None
        for attempt in range(retries):
            try:
                async with recaptchav2.AsyncSolver(self.page) as solver:
                    token = await solver.solve_recaptcha(
                        wait=True, image_challenge=image_challenge
                    )
                    if token:
                        return token
            except Exception:
                if attempt == retries - 1:
                    return None
                await asyncio.sleep(1)
        return None

    async def _resolve_captcha(self):
        captcha_type = await self._detect_recaptcha()

        if not captcha_type:
            return True

        if captcha_type == "v3":
            token = await self._solve_recaptcha_v3(retries=2)
            if token:
                await asyncio.sleep(2)
                return True

            token = await self._solve_recaptcha_v2(retries=1)
            if token:
                await asyncio.sleep(2)
                return bool(token)

        elif captcha_type == "v2":
            token = await self._solve_recaptcha_v2(retries=2)
            if token:
                await asyncio.sleep(2)
                return True

            token = await self._solve_recaptcha_v3(retries=1)
            if token:
                await asyncio.sleep(2)
                return bool(token)

        return True

    async def get_content(self):
        html = await self.page.content()
        return BeautifulSoup(html, "html.parser")

    async def fetch(self, url):
        try:
            await self.start()
            await self.goto(url)

            await asyncio.sleep(3)

            initial_captcha = await self._detect_recaptcha()

            if initial_captcha:
                await self._resolve_captcha()
                await asyncio.sleep(5)

                try:
                    await self.page.wait_for_selector(
                        'iframe[src*="recaptcha"]', state="hidden", timeout=10000
                    )
                except Exception:
                    pass

                await asyncio.sleep(3)

            await self.page.wait_for_load_state(
                "networkidle", timeout=self.settings.BROWSER_TIMEOUT
            )

            await asyncio.sleep(3)

            soup = await self.get_content()
            return soup

        except Exception as e:
            raise Exception(f"Erro ao fazer fetch de {url}: {str(e)}")
        finally:
            await self.close()

    def fetch_with_cloudscraper(self, url):
        try:
            scraper = cloudscraper.create_scraper(
                browser={"browser": "chrome", "platform": "windows", "desktop": True}
            )
            headers = {
                "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
                "User-Agent": self.user_agent,
            }
            response = scraper.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            return soup
        except Exception as e:
            raise Exception(f"Erro ao fazer fetch com cloudscraper de {url}: {str(e)}")

    async def fetch_with_fallback(self, url):
        try:
            return self.fetch_with_cloudscraper(url)
        except Exception:
            return await self.fetch(url)

    async def close(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def fetch_with_drission(self, url: str) -> BeautifulSoup:
        """
        Fetch page using DrissionPage (Chromium-based, harder to detect).
        Falls back to cloudscraper if DrissionPage is not available.
        Automatically attempts reCAPTCHA solving via audio challenge.
        """
        if not DRISSION_AVAILABLE:
            _log.warning(
                "[drission] DrissionPage not available, falling back to cloudscraper"
            )
            return self.fetch_with_cloudscraper(url)

        options = ChromiumOptions()
        for arg in [
            "-no-first-run",
            "-force-color-profile=srgb",
            "-metrics-recording-only",
            "-password-store=basic",
            "-use-mock-keychain",
            "-disable-background-mode",
            "-enable-features=NetworkService,NetworkServiceInProcess",
            "-disable-features=FlashDeprecationWarning",
            "-deny-permission-prompts",
            "-disable-gpu",
            "-accept-lang=en-US",
            "--disable-usage-stats",
            "--disable-crash-reporter",
            "--no-sandbox",
        ]:
            options.set_argument(arg)

        if self.settings.HEADLESS:
            options.headless(True)

        driver = ChromiumPage(addr_or_opts=options)
        try:
            driver.get(url)
            import time as _time

            _time.sleep(3)

            # Check for reCAPTCHA and solve if present
            try:
                if driver.ele("@title=reCAPTCHA", timeout=2):
                    _log.info("[drission] reCAPTCHA detected — attempting audio solve")
                    solver = DrissionRecaptchaSolver(driver)
                    solver.solve()
                    _time.sleep(2)
            except Exception as exc:
                _log.warning("[drission] reCAPTCHA solve failed: %s", exc)

            html = driver.html
            return BeautifulSoup(html, "html.parser")
        finally:
            driver.quit()
