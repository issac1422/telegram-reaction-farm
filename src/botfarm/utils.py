"""
Utility functions and helpers for the bot farm.
"""

from __future__ import annotations

import random
import string
from datetime import datetime
from typing import Any

from loguru import logger


def generate_bot_name(prefix: str = "AutoReactBot") -> str:
    """
    Generate a unique bot name with random suffix.

    Args:
        prefix: Name prefix for the bot.

    Returns:
        Generated bot name (e.g., "AutoReactBot_7482").
    """
    suffix = random.randint(1000, 9999)
    return f"{prefix}_{suffix}"


def generate_bot_username(prefix: str = "reactbot") -> str:
    """
    Generate a unique bot username ending with 'bot'.

    Bot usernames must:
    - Be 5-32 characters
    - Contain only lowercase letters, numbers, and underscores
    - End with 'bot' (BotFather requirement)

    Args:
        prefix: Username prefix.

    Returns:
        Generated username (e.g., "reactbot_7f3k9p_bot").
    """
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"{prefix}_{suffix}_bot"


def extract_bot_token(text: str) -> str | None:
    """
    Extract bot API token from BotFather's response message.

    Token format: 1234567890:AAFxxxxxxxxxxxxxxxxxxxxxxxxxxx

    Args:
        text: Message text from BotFather.

    Returns:
        Extracted token or None if not found.
    """
    import re

    if not text:
        return None

    lines = text.split("\n")

    # Look for token after "HTTP API:" line
    for i, line in enumerate(lines):
        if "api" in line.lower() and ":" in line:
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                pattern = r"^(\d{8,10}:[A-Za-z0-9_-]{30,50})$"
                if match := re.match(pattern, next_line):
                    logger.debug("Found token on separate line")
                    return match.group(1)

        # Check for inline token
        pattern = r"\b(\d{8,10}:[A-Za-z0-9_-]{30,50})\b"
        if match := re.search(pattern, line):
            logger.debug("Found inline token")
            return match.group(1)

    # Fallback with more lenient pattern
    pattern = r"\b(\d{8,10}:[A-Za-z0-9_-]{25,50})\b"
    if match := re.search(pattern, text):
        logger.debug("Found token with fallback pattern")
        return match.group(1)

    logger.warning("No token found in message")
    return None


def format_timestamp(dt: datetime | None = None) -> str:
    """
    Format datetime as ISO-like string for storage.

    Args:
        dt: Datetime to format (defaults to now).

    Returns:
        Formatted timestamp string.
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def parse_timestamp(timestamp: str) -> datetime:
    """
    Parse timestamp string back to datetime.

    Args:
        timestamp: Timestamp string to parse.

    Returns:
        Parsed datetime object.
    """
    return datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")


def truncate_token(token: str, visible_chars: int = 20) -> str:
    """
    Truncate bot token for safe display.

    Args:
        token: Full bot token.
        visible_chars: Number of characters to show.

    Returns:
        Truncated token with ellipsis.
    """
    if len(token) <= visible_chars:
        return token
    return f"{token[:visible_chars]}..."


def select_random_emoji(emojis: list[str]) -> str:
    """
    Select a random emoji from the provided list.

    Args:
        emojis: List of emoji strings.

    Returns:
        Randomly selected emoji.
    """
    return random.choice(emojis)


def calculate_delay(min_delay: float, max_delay: float) -> float:
    """
    Calculate random delay within specified range.

    Args:
        min_delay: Minimum delay in seconds.
        max_delay: Maximum delay in seconds.

    Returns:
        Random delay value.
    """
    return random.uniform(min_delay, max_delay)


def sanitize_channel_id(channel_id: str | int) -> int:
    """
    Sanitize and validate channel ID.

    Args:
        channel_id: Channel ID as string or integer.

    Returns:
        Integer channel ID.

    Raises:
        ValueError: If channel ID is invalid.
    """
    try:
        return int(channel_id)
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid channel ID: {channel_id}") from e


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.

    Args:
        seconds: Duration in seconds.

    Returns:
        Formatted duration string (e.g., "2 minutes 34 seconds").
    """
    minutes = int(seconds // 60)
    secs = int(seconds % 60)

    parts = []
    if minutes > 0:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    if secs > 0 or not parts:
        parts.append(f"{secs} second{'s' if secs != 1 else ''}")

    return " ".join(parts)


def chunk_list(items: list[Any], chunk_size: int) -> list[list[Any]]:
    """
    Split a list into chunks of specified size.

    Args:
        items: List to split.
        chunk_size: Size of each chunk.

    Returns:
        List of chunks.
    """
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]
