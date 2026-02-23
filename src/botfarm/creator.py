"""
Bot creation automation via @BotFather.

Uses Telethon to automate conversations with BotFather for
creating new Telegram bots programmatically.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Callable

from loguru import logger
from telethon import TelegramClient
from telethon.errors import FloodWaitError, SessionPasswordNeededError

from .config import BotFarmSettings, settings
from .storage import BotStorage, get_storage
from .utils import (
    extract_bot_token,
    format_duration,
    generate_bot_name,
    generate_bot_username,
)


class BotCreator:
    """
    Automates bot creation through @BotFather.

    Handles the complete flow: authentication, /newbot command,
    name/username submission, and token extraction. Includes
    rate limit handling and graceful error recovery.

    Attributes:
        client: Telethon client instance.
        storage: Bot storage instance.
    """

    BOTFATHER_USERNAME = "BotFather"

    def __init__(self, storage: BotStorage | None = None) -> None:
        """
        Initialize the bot creator.

        Args:
            storage: Optional storage instance. Uses global
                instance if not provided.
        """
        self._settings = settings
        self._storage = storage or get_storage()
        self._client: TelegramClient | None = None
        self._stop_flag = False
        self._created_bots: list[dict[str, Any]] = []

    @property
    def client(self) -> TelegramClient | None:
        """Get the Telethon client."""
        return self._client

    @property
    def created_bots(self) -> list[dict[str, Any]]:
        """Get list of bots created in current session."""
        return self._created_bots.copy()

    async def initialize(self) -> None:
        """
        Initialize and authenticate the Telethon client.

        Handles phone number authentication on first run and
        2FA if enabled. Session is persisted to disk.

        Raises:
            ValueError: If API credentials are invalid.
        """
        logger.info("Initializing Telethon client...")

        self._client = TelegramClient(
            str(self._settings.session_path),
            self._settings.api_id,
            self._settings.api_hash,
        )

        await self._client.start()

        if not await self._client.is_user_authorized():
            logger.info("User not authorized, starting authentication...")
            await self._authenticate()

        logger.info("Telethon client initialized successfully")

    async def _authenticate(self) -> None:
        """Handle user authentication flow."""
        await self._client.send_code_request()  # type: ignore[union-attr]

        phone = input("\n📱 Enter phone number (with country code): ").strip()
        await self._client.send_code_request(phone)  # type: ignore[union-attr]

        code = input("🔐 Enter verification code: ").strip()

        try:
            await self._client.sign_in(phone=phone, code=code)  # type: ignore[union-attr]
        except SessionPasswordNeededError:
            logger.info("2FA required")
            password = input("🔒 Enter 2FA password: ").strip()
            await self._client.sign_in(password=password)  # type: ignore[union-attr]

    async def close(self) -> None:
        """Close the Telethon client connection."""
        if self._client:
            await self._client.disconnect()
            logger.info("Telethon client disconnected")

    def stop(self) -> None:
        """Signal the creator to stop creating bots."""
        logger.info("Stop signal received")
        self._stop_flag = True

    def reset(self) -> None:
        """Reset state for a new creation session."""
        self._stop_flag = False
        self._created_bots = []
        logger.debug("Bot creator reset")

    async def create_single_bot(
        self,
        name: str | None = None,
        username: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Create a single bot through BotFather.

        Args:
            name: Bot display name (auto-generated if None).
            username: Bot username (auto-generated if None).

        Returns:
            Bot dictionary with metadata, or None if failed.
        """
        if self._stop_flag or self._client is None:
            return None

        name = name or generate_bot_name(self._settings.bot_name_prefix)
        username = username or generate_bot_username()

        logger.info(f"Creating bot: {name} (@{username})")

        try:
            # Step 1: Send /newbot
            await self._send_message("/newbot")
            await asyncio.sleep(3)

            if self._stop_flag:
                return None

            # Step 2: Send bot name
            await self._send_message(name)
            await asyncio.sleep(3)

            if self._stop_flag:
                return None

            # Step 3: Send bot username
            await self._send_message(username)
            await asyncio.sleep(6)

            if self._stop_flag:
                return None

            # Step 4: Extract token from response
            token = await self._extract_token_from_messages()

            if not token:
                logger.warning(f"Failed to create bot: {name}")
                return None

            # Save to storage
            bot_data = await self._storage.add_bot(name, username, token)
            self._created_bots.append(bot_data)

            logger.info(f"Bot created successfully: {name}")
            return bot_data

        except FloodWaitError as e:
            wait_time = e.seconds
            logger.warning(f"Rate limit hit, waiting {wait_time}s")
            await asyncio.sleep(wait_time)
            return None
        except Exception as e:
            logger.exception(f"Error creating bot: {e}")
            return None

    async def _send_message(self, text: str) -> bool:
        """
        Send a message to BotFather.

        Args:
            text: Message text to send.

        Returns:
            True if sent successfully.
        """
        try:
            await self._client.send_message(  # type: ignore[union-attr]
                self.BOTFATHER_USERNAME, text
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return False

    async def _extract_token_from_messages(self) -> str | None:
        """
        Extract bot token from recent BotFather messages.

        Returns:
            Extracted token or None if not found.
        """
        try:
            messages = await self._client.get_messages(  # type: ignore[union-attr]
                self.BOTFATHER_USERNAME, limit=10
            )

            for msg in messages:
                if msg.text:
                    if token := extract_bot_token(msg.text):
                        logger.debug("Token extracted from BotFather message")
                        return token

            logger.warning("No token found in recent messages")
            return None

        except Exception as e:
            logger.error(f"Error extracting token: {e}")
            return None

    async def create_bots_continuous(
        self,
        progress_callback: Callable[[int, list[dict[str, Any]]], Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Continuously create bots until stopped.

        Args:
            progress_callback: Optional callback(current_count, bots_list).

        Returns:
            List of created bot dictionaries.
        """
        self.reset()

        logger.info("Starting continuous bot creation...")
        logger.info("Press ESC to stop")

        await asyncio.sleep(0.5)  # Initial delay

        while not self._stop_flag:
            bot = await self.create_single_bot()

            if bot:
                logger.info(f"Created: {bot['name']} (@{bot['username']})")

                if progress_callback:
                    await progress_callback(len(self._created_bots), self._created_bots)

            if self._stop_flag:
                break

            # Delay between creations with interrupt check
            delay = self._settings.bot_creation_delay
            for _ in range(int(delay * 10)):
                if self._stop_flag:
                    break
                await asyncio.sleep(0.1)

        logger.info(f"Creation session complete: {len(self._created_bots)} bots")
        return self._created_bots

    def get_stats(self) -> dict[str, Any]:
        """
        Get statistics for current session.

        Returns:
            Dictionary with session statistics.
        """
        return {
            "total_created": len(self._created_bots),
            "bots": self._created_bots.copy(),
        }
