"""
Persistent storage for bot data.

Handles reading and writing bot information to JSON with
async-safe operations and proper error handling.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import aiofiles
from loguru import logger

from .config import BotFarmSettings
from .utils import format_timestamp


class BotStorage:
    """
    Async-safe storage for bot information.

    Stores bot data in JSON format with thread-safe operations
    using asyncio locks. All operations are atomic and handle
    errors gracefully.

    Attributes:
        json_path: Path to the JSON storage file.
        bots: In-memory list of bot dictionaries.
    """

    def __init__(self, json_path: Path | None = None) -> None:
        """
        Initialize bot storage.

        Args:
            json_path: Optional path to JSON file. Defaults to
                settings.bots_json_path if not provided.
        """
        if json_path is None:
            settings = BotFarmSettings()
            json_path = settings.bots_json_path

        self.json_path = json_path
        self._lock = asyncio.Lock()
        self._bots: list[dict[str, Any]] = []

    async def load(self) -> list[dict[str, Any]]:
        """
        Load bots from JSON file.

        Creates an empty file if it doesn't exist. Handles
        JSON decode errors gracefully by starting fresh.

        Returns:
            List of bot dictionaries.
        """
        async with self._lock:
            if not self.json_path.exists():
                logger.debug(f"Storage file does not exist: {self.json_path}")
                self._bots = []
                return self._bots

            try:
                async with aiofiles.open(self.json_path, "r", encoding="utf-8") as f:
                    content = await f.read()
                    self._bots = json.loads(content)
                    logger.info(f"Loaded {len(self._bots)} bot(s) from storage")
            except json.JSONDecodeError as e:
                logger.warning(f"JSON decode error, starting fresh: {e}")
                self._bots = []
            except OSError as e:
                logger.error(f"Storage load error: {e}")
                self._bots = []

            return self._bots

    async def save(self) -> bool:
        """
        Save current bots list to JSON file.

        Returns:
            True if save was successful, False otherwise.
        """
        async with self._lock:
            return await self._save_internal()

    async def _save_internal(self) -> bool:
        """
        Internal save without acquiring lock.

        Caller must hold the lock before calling this method.

        Returns:
            True if save was successful, False otherwise.
        """
        try:
            content = json.dumps(self._bots, indent=2, ensure_ascii=False)
            async with aiofiles.open(self.json_path, "w", encoding="utf-8") as f:
                await f.write(content)
            logger.debug(f"Saved {len(self._bots)} bot(s) to {self.json_path}")
            return True
        except OSError as e:
            logger.error(f"Storage save error: {e}")
            return False

    async def add_bot(
        self, name: str, username: str, token: str
    ) -> dict[str, Any]:
        """
        Add a new bot to storage.

        Args:
            name: Bot display name.
            username: Bot username (without @).
            token: Bot API token from BotFather.

        Returns:
            The created bot dictionary with metadata.
        """
        async with self._lock:
            bot = {
                "name": name,
                "username": username,
                "token": token,
                "created_at": format_timestamp(),
            }
            self._bots.append(bot)
            await self._save_internal()
            logger.info(f"Added bot: {name} (@{username})")
            return bot

    async def remove_bot(self, token: str) -> dict[str, Any] | None:
        """
        Remove a bot by its token.

        Args:
            token: Bot API token to match.

        Returns:
            The removed bot dictionary or None if not found.
        """
        async with self._lock:
            for i, bot in enumerate(self._bots):
                if bot["token"] == token:
                    removed = self._bots.pop(i)
                    await self._save_internal()
                    logger.info(f"Removed bot: {removed['name']}")
                    return removed
            logger.warning(f"Bot not found for removal: {token[:20]}...")
            return None

    async def remove_latest(self, count: int) -> list[dict[str, Any]]:
        """
        Remove the latest N bots from storage.

        Args:
            count: Number of bots to remove.

        Returns:
            List of removed bot dictionaries.
        """
        async with self._lock:
            removed: list[dict[str, Any]] = []
            actual_count = min(count, len(self._bots))

            for _ in range(actual_count):
                if self._bots:
                    removed.append(self._bots.pop())

            if removed:
                await self._save_internal()
                logger.info(f"Removed {len(removed)} latest bot(s)")

            return removed

    async def remove_all(self) -> list[dict[str, Any]]:
        """
        Remove all bots from storage.

        Returns:
            List of all removed bot dictionaries.
        """
        async with self._lock:
            removed = self._bots.copy()
            self._bots = []
            await self._save_internal()
            logger.info(f"Removed all {len(removed)} bot(s)")
            return removed

    async def get_all(self) -> list[dict[str, Any]]:
        """
        Get all bots from storage.

        Returns:
            Copy of the bots list to prevent external modification.
        """
        async with self._lock:
            return self._bots.copy()

    async def get_count(self) -> int:
        """
        Get the total number of bots in storage.

        Returns:
            Number of bots.
        """
        async with self._lock:
            return len(self._bots)

    async def clear(self) -> None:
        """
        Clear all bots from memory without saving.

        Used for fresh reload or testing purposes.
        """
        async with self._lock:
            self._bots = []
            logger.debug("Cleared storage from memory")

    async def get_by_username(self, username: str) -> dict[str, Any] | None:
        """
        Find a bot by username.

        Args:
            username: Bot username to search for.

        Returns:
            Bot dictionary or None if not found.
        """
        async with self._lock:
            for bot in self._bots:
                if bot["username"] == username:
                    return bot
            return None

    async def get_by_name(self, name: str) -> dict[str, Any] | None:
        """
        Find a bot by name.

        Args:
            name: Bot name to search for.

        Returns:
            Bot dictionary or None if not found.
        """
        async with self._lock:
            for bot in self._bots:
                if bot["name"] == name:
                    return bot
            return None


# Global storage instance (singleton pattern)
_storage_instance: BotStorage | None = None


def get_storage() -> BotStorage:
    """
    Get or create the global storage instance.

    Returns:
        BotStorage singleton instance.
    """
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = BotStorage()
    return _storage_instance


def reset_storage() -> None:
    """
    Reset the global storage instance.

    Used primarily for testing purposes.
    """
    global _storage_instance
    _storage_instance = None


# Import asyncio here to avoid circular imports
import asyncio
