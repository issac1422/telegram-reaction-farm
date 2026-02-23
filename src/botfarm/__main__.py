"""
Telegram Bot Farm - Main Entry Point

Usage:
    python -m botfarm
    python -m botfarm --help
"""

from __future__ import annotations

import asyncio
import sys

import loguru
from rich.console import Console

from .cli import BotFarmCLI
from .config import settings


def setup_logging() -> None:
    """Configure application logging."""
    loguru.logger.remove()

    # Console output with colors
    loguru.logger.add(
        sys.stderr,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True,
    )

    # Optional file output
    if settings.log_file:
        loguru.logger.add(
            settings.log_file,
            format=settings.log_format,
            level="DEBUG",
            rotation="10 MB",
            retention="7 days",
        )


def main() -> int:
    """
    Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure).
    """
    console = Console()

    # Setup logging
    setup_logging()

    async def run() -> int:
        """Async runner."""
        cli = BotFarmCLI()

        if not await cli.initialize():
            return 1

        await cli.run_loop()
        return 0

    try:
        return asyncio.run(run())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted.[/yellow]")
        return 0
    except Exception as e:
        console.print(f"[bold red]Fatal error:[/bold red] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
