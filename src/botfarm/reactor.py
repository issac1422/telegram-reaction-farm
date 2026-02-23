"""
Reaction bot system using aiogram.

Manages multiple bots that monitor channel posts and react
with random emojis after configurable delays.
"""

from __future__ import annotations

import asyncio
import random
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.methods import SetMessageReaction
from aiogram.types import Message, ReactionTypeEmoji
from loguru import logger

from .config import settings
from .storage import BotStorage, get_storage
from .utils import calculate_delay, select_random_emoji


class ReactionBot:
    """
    Individual reaction bot instance.

    Monitors channel posts using aiogram's get_updates method
    and reacts with random emojis after a delay.

    Attributes:
        token: Bot API token.
        name: Bot display name.
        username: Bot username.
    """

    def __init__(
        self, token: str, name: str, username: str
    ) -> None:
        """
        Initialize a reaction bot.

        Args:
            token: Bot API token.
            name: Bot display name.
            username: Bot username.
        """
        self.token = token
        self.name = name
        self.username = username

        self._bot: Bot | None = None
        self._dp: Dispatcher | None = None
        self._running = False
        self._task: asyncio.Task[Any] | None = None
        self._seen_ids: set[int] = set()

    async def initialize(self) -> None:
        """Initialize bot and dispatcher."""
        self._bot = Bot(
            token=self.token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        self._dp = Dispatcher()

        # Register command handlers
        self._dp.message(Command("start"))(self._handle_start)
        self._dp.message(Command("help"))(self._handle_help)

    async def _handle_start(self, message: Message) -> None:
        """Handle /start command."""
        await message.answer(
            f"👋 Hello! I'm <b>{self.name}</b>\n\n"
            f"I automatically react to posts in the channel!"
        )

    async def _handle_help(self, message: Message) -> None:
        """Handle /help command."""
        await message.answer(
            "📖 <b>Commands:</b>\n\n"
            f"/start - Start the bot\n"
            f"/help - Show this help"
        )

    async def _handle_update(self, message: Message) -> None:
        """
        Handle incoming channel posts.

        Args:
            message: The message to process.
        """
        if not self._running or not message:
            return

        if message.chat.type != "channel":
            return

        if str(message.chat.id) != str(settings.channel_id):
            return

        if message.message_id in self._seen_ids:
            return

        self._seen_ids.add(message.message_id)
        logger.debug(f"{self.name}: New message {message.message_id}")

        # Schedule reaction
        asyncio.create_task(self._react(message.chat.id, message.message_id))

        # Memory management
        if len(self._seen_ids) > 100:
            self._seen_ids = set(list(self._seen_ids)[-100:])

    async def _react(self, chat_id: int | str, message_id: int) -> None:
        """
        React to a message with random emoji.

        Args:
            chat_id: Chat ID where message is located.
            message_id: Message ID to react to.
        """
        delay = calculate_delay(
            settings.reaction_delay_min, settings.reaction_delay_max
        )
        await asyncio.sleep(delay)

        emoji = select_random_emoji(settings.reaction_emojis)

        try:
            await self._bot(  # type: ignore[union-attr]
                SetMessageReaction(
                    chat_id=chat_id,
                    message_id=message_id,
                    reaction=[ReactionTypeEmoji(emoji=emoji)],
                    is_big=False,
                )
            )
            logger.info(f"{self.name}: Reacted {emoji} to {message_id}")
        except Exception as e:
            logger.warning(f"{self.name}: Failed to react: {e}")

    async def _poll_updates(self) -> None:
        """Poll for updates using get_updates."""
        offset = 0
        logger.info(f"{self.name}: Starting update polling")

        while self._running and self._bot:
            try:
                updates = await self._bot.get_updates(
                    offset=offset, timeout=30
                )

                for update in updates:
                    offset = update.update_id + 1

                    if update.channel_post:
                        await self._handle_update(update.channel_post)
                    elif update.edited_channel_post:
                        await self._handle_update(update.edited_channel_post)
                    elif update.message:
                        await self._handle_update(update.message)

            except Exception as e:
                logger.warning(f"{self.name}: Poll error: {e}")
                await asyncio.sleep(5)

    async def start(self) -> bool:
        """
        Start the bot's channel monitoring.

        Returns:
            True if started successfully, False otherwise.
        """
        if self._running:
            return True

        await self.initialize()
        self._running = True

        logger.info(f"Starting bot: {self.name}")

        # Verify admin status
        try:
            member = await self._bot.get_chat_member(  # type: ignore[union-attr]
                settings.channel_id, (await self._bot.get_me()).id  # type: ignore[union-attr]
            )
            if member.status not in ["administrator", "creator"]:
                logger.error(
                    f"Bot @{self.username} is not an admin in the channel"
                )
                self._running = False
                await self.stop()
                return False
            logger.info(f"{self.name}: Admin status verified")
        except Exception as e:
            logger.warning(f"Could not verify admin status: {e}")

        # Start polling
        self._task = asyncio.create_task(self._poll_updates())
        logger.info(f"{self.name}: Now monitoring channel")

        return True

    async def stop(self) -> None:
        """Stop the bot and cleanup resources."""
        self._running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        if self._bot:
            await self._bot.session.close()
            await self._bot.close()
            self._bot = None

        logger.info(f"{self.name}: Stopped")

    @property
    def is_running(self) -> bool:
        """Check if bot is currently running."""
        return self._running


class BotFarmReactor:
    """
    Manages multiple reaction bots.

    Coordinates starting, stopping, and monitoring multiple
    reaction bot instances.

    Attributes:
        storage: Bot storage instance.
    """

    def __init__(self, storage: BotStorage | None = None) -> None:
        """
        Initialize the reactor.

        Args:
            storage: Optional storage instance.
        """
        self._storage = storage or get_storage()
        self._bots: list[ReactionBot] = []
        self._running = False

    async def load_bots(self) -> list[dict[str, Any]]:
        """
        Load bots from storage and create instances.

        Returns:
            List of bot data dictionaries.
        """
        bots_data = await self._storage.get_all()
        self._bots = [
            ReactionBot(
                token=bot["token"],
                name=bot["name"],
                username=bot["username"],
            )
            for bot in bots_data
        ]
        logger.info(f"Loaded {len(self._bots)} bot(s) for reactions")
        return bots_data

    async def start_all(self) -> tuple[bool, int]:
        """
        Start all loaded bots.

        Returns:
            Tuple of (success, number of bots started).
        """
        if not self._bots:
            await self.load_bots()

        if not self._bots:
            return False, 0

        self._running = True
        started = 0

        for bot in self._bots:
            try:
                if await bot.start():
                    started += 1
            except Exception as e:
                logger.error(f"Failed to start bot {bot.name}: {e}")

        logger.info(f"Started {started}/{len(self._bots)} bots")
        return started > 0, started

    async def stop_all(self) -> None:
        """Stop all running bots."""
        self._running = False

        for bot in self._bots:
            try:
                await bot.stop()
            except Exception as e:
                logger.error(f"Error stopping bot {bot.name}: {e}")

        self._bots = []
        logger.info("All bots stopped")

    @property
    def active_count(self) -> int:
        """Get count of active bots."""
        return sum(1 for b in self._bots if b.is_running)

    @property
    def total_count(self) -> int:
        """Get total loaded bots."""
        return len(self._bots)


# Global reactor instance
_reactor_instance: BotFarmReactor | None = None


def get_reactor() -> BotFarmReactor:
    """
    Get or create the global reactor instance.

    Returns:
        BotFarmReactor singleton instance.
    """
    global _reactor_instance
    if _reactor_instance is None:
        _reactor_instance = BotFarmReactor()
    return _reactor_instance


def reset_reactor() -> None:
    """Reset the global reactor instance."""
    global _reactor_instance
    if _reactor_instance:
        asyncio.create_task(_reactor_instance.stop_all())
    _reactor_instance = None
