"""
Telegram Bot Farm - Automated bot creation and reaction system.

A professional-grade tool for creating and managing Telegram bots
with automated reaction capabilities for channel posts.
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from .config import settings
from .storage import BotStorage
from .creator import BotCreator
from .reactor import BotFarmReactor
from .cli import BotFarmCLI

__all__ = [
    "__version__",
    "settings",
    "BotStorage",
    "BotCreator",
    "BotFarmReactor",
    "BotFarmCLI",
]
