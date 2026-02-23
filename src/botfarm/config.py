"""
Configuration management using Pydantic Settings.

Provides type-safe configuration with environment variable support,
validation, and sensible defaults.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotFarmSettings(BaseSettings):
    """
    Application settings for Telegram Bot Farm.

    All settings can be configured via environment variables
    or a .env file. Settings are validated on initialization.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # Telegram API Configuration (Required)
    # -------------------------------------------------------------------------

    api_id: Annotated[
        int,
        Field(description="Telegram API ID from my.telegram.org"),
    ] = Field(..., alias="API_ID")

    api_hash: Annotated[
        str,
        Field(description="Telegram API Hash from my.telegram.org"),
    ] = Field(..., alias="API_HASH")

    channel_id: Annotated[
        int,
        Field(description="Target channel ID for reactions (must be integer)"),
    ] = Field(..., alias="CHANNEL_ID")

    # -------------------------------------------------------------------------
    # Bot Creation Settings (Optional with defaults)
    # -------------------------------------------------------------------------

    bot_name_prefix: Annotated[
        str,
        Field(description="Prefix for auto-generated bot names"),
    ] = Field(default="AutoReactBot", alias="BOT_NAME_PREFIX")

    bot_creation_delay: Annotated[
        float,
        Field(description="Delay between bot creations in seconds"),
        ge=1.0,
        le=60.0,
    ] = Field(default=5.0, alias="BOT_CREATION_DELAY")

    # -------------------------------------------------------------------------
    # Reaction Settings (Optional with defaults)
    # -------------------------------------------------------------------------

    reaction_delay_min: Annotated[
        float,
        Field(description="Minimum delay before reacting (seconds)"),
        ge=0.1,
        le=10.0,
    ] = Field(default=0.8, alias="REACTION_DELAY_MIN")

    reaction_delay_max: Annotated[
        float,
        Field(description="Maximum delay before reacting (seconds)"),
        ge=0.5,
        le=30.0,
    ] = Field(default=6.5, alias="REACTION_DELAY_MAX")

    reaction_emojis: Annotated[
        list[str],
        Field(description="List of emojis available for reactions"),
    ] = Field(
        default=["👍", "❤️", "🔥", "😍", "👏", "🎉", "💯", "😱", "🤩"],
        alias="REACTION_EMOJIS",
    )

    # -------------------------------------------------------------------------
    # Storage Settings
    # -------------------------------------------------------------------------

    data_dir: Annotated[
        Path,
        Field(description="Directory for storing bots.json and sessions"),
    ] = Field(default=Path("data"), alias="DATA_DIR")

    # -------------------------------------------------------------------------
    # Logging Settings
    # -------------------------------------------------------------------------

    log_level: Annotated[
        str,
        Field(description="Logging level (DEBUG, INFO, WARNING, ERROR)"),
    ] = Field(default="INFO", alias="LOG_LEVEL")

    log_file: Annotated[
        str | None,
        Field(description="Log file path (None for console only)"),
    ] = Field(default=None, alias="LOG_FILE")

    # -------------------------------------------------------------------------
    # Validators
    # -------------------------------------------------------------------------

    @field_validator("api_id")
    @classmethod
    def validate_api_id(cls, v: int) -> int:
        """Validate API ID is a positive integer."""
        if v <= 0:
            raise ValueError("API_ID must be a positive integer")
        return v

    @field_validator("api_hash")
    @classmethod
    def validate_api_hash(cls, v: str) -> str:
        """Validate API Hash is non-empty and proper length."""
        v = v.strip()
        if not v:
            raise ValueError("API_HASH cannot be empty")
        if len(v) < 10:
            raise ValueError("API_HASH appears too short")
        return v

    @field_validator("channel_id")
    @classmethod
    def validate_channel_id(cls, v: int) -> int:
        """Validate channel ID format."""
        if v == 0:
            raise ValueError("CHANNEL_ID cannot be zero")
        # Telegram channel IDs typically start with -100
        if v > 0 and v < 1000000000:
            # Could be a valid user ID, but warn for channel
            pass  # Allow but user should verify
        return v

    @field_validator("reaction_emojis", mode="before")
    @classmethod
    def parse_reaction_emojis(cls, v: str | list[str]) -> list[str]:
        """Parse reaction emojis from comma-separated string or list."""
        if isinstance(v, list):
            return [emoji.strip() for emoji in v if emoji.strip()]
        if isinstance(v, str):
            return [emoji.strip() for emoji in v.split(",") if emoji.strip()]
        return v

    # -------------------------------------------------------------------------
    # Computed Properties
    # -------------------------------------------------------------------------

    @property
    def session_path(self) -> Path:
        """Get path for Telethon session file."""
        return self.data_dir / "telegram_session"

    @property
    def bots_json_path(self) -> Path:
        """Get path for bots.json storage file."""
        return self.data_dir / "bots.json"

    @property
    def log_format(self) -> str:
        """Get log format string."""
        return (
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )

    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------

    def ensure_data_dir(self) -> None:
        """Create data directory if it doesn't exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def is_configured(self) -> bool:
        """Check if all required settings are configured."""
        return bool(self.api_id and self.api_hash and self.channel_id)


@lru_cache
def get_settings() -> BotFarmSettings:
    """
    Get cached settings instance.

    Returns:
        BotFarmSettings instance (cached).
    """
    return BotFarmSettings()  # type: ignore[call-arg]


# Convenience alias
settings = get_settings()
