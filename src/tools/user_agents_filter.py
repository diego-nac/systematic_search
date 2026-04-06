"""User agent filtering for source-specific browser requirements."""

import re
from typing import List, Optional


def extract_browser_name(user_agent: str) -> Optional[str]:
    """
    Extract browser name from user agent string.
    Returns: 'chrome', 'firefox', 'edge', 'safari', or None
    """
    ua_lower = user_agent.lower()

    # Check for Edge (must be before Chrome as Edge has Chrome in UA)
    if "edg/" in ua_lower or "edge/" in ua_lower:
        return "edge"

    # Check for Chrome (must be before Safari as Chrome has Safari in UA)
    if "chrome/" in ua_lower and "chromium" not in ua_lower:
        return "chrome"

    # Check for Firefox
    if "firefox/" in ua_lower:
        return "firefox"

    # Check for Safari (must be last as it's in many UAs)
    if "safari/" in ua_lower and "chrome/" not in ua_lower:
        return "safari"

    # Chromium-based browsers (fallback to chrome-like)
    if "chromium/" in ua_lower:
        return "chrome"

    return None


def filter_sciencedirect_user_agents(user_agents: List[str]) -> List[str]:
    """
    Filter user agents for ScienceDirect compatibility.
    ScienceDirect accepts: Chrome (last 3), Firefox (last 3), Edge (last 2), Safari (last 2)

    Args:
        user_agents: List of user agent strings

    Returns:
        Filtered list of user agents compatible with ScienceDirect
    """
    accepted_browsers = {"chrome", "firefox", "edge", "safari"}
    filtered = [
        ua for ua in user_agents if extract_browser_name(ua) in accepted_browsers
    ]
    return filtered if filtered else user_agents  # Fallback to all if no matches
