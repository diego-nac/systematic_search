from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Playwright (browser-based scrapers)
    HEADLESS: bool = False
    BROWSER_TIMEOUT: int = (
        60000  # Increased from 30s to 60s for slow sites like Springer
    )
    NAVIGATION_WAIT_UNTIL: str = (
        "networkidle"  # Changed from "load" to "networkidle" for better rendering
    )
    VIEWPORT_WIDTH: int = 1280
    VIEWPORT_HEIGHT: int = 720
    # Modern user agents updated 2024-2025 (for ScienceDirect & similar)
    MODERN_USER_AGENTS: list = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1.1 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
        "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0",
    ]
    USER_AGENTS_URL: str = "https://raw.githubusercontent.com/dillonkmcquade/user-agents/main/user-agents.txt"

    # Universal scraper defaults
    PAGE_SIZE: int = 10
    REQUEST_TIMEOUT: int = 10
    NUM_RETRIES: int = 3
    DELAY_SECONDS: float = 5.0  # Delay gentil entre requisições
    USER_AGENT: str = "systematic-search/0.1 (research; contact via github)"

    # API Keys
    SEMANTIC_SCHOLAR_API_KEY: str = ""

    # Output
    DATA_DIR: str = "data"

    class Config:
        env_file = ".env"


def get_env() -> Settings:
    return Settings()
