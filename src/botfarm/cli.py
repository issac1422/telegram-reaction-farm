"""
Interactive CLI with Rich terminal UI.

Provides a command-driven interface for managing the bot farm
with beautiful tables, panels, and real-time feedback.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .config import settings
from .creator import BotCreator
from .keyboard import ESCKeyListener, get_keyboard_listener
from .reactor import BotFarmReactor, get_reactor
from .storage import get_storage
from .utils import format_duration, truncate_token


class BotFarmCLI:
    """
    Interactive CLI for Telegram Bot Farm.

    Handles command parsing, execution, and Rich-based UI
    rendering for all operations.

    Attributes:
        console: Rich console instance.
    """

    def __init__(self) -> None:
        """Initialize the CLI."""
        self.console = Console()
        self._storage = get_storage()
        self._creator: BotCreator | None = None
        self._reactor: BotFarmReactor | None = None
        self._keyboard: ESCKeyListener | None = None
        self._creation_start: float | None = None

    async def initialize(self) -> bool:
        """
        Initialize CLI components.

        Returns:
            True if initialization successful.
        """
        self._print_header()

        # Validate configuration
        if not settings.is_configured():
            self._print_config_error()
            return False

        # Initialize components
        self._creator = BotCreator()
        self._reactor = get_reactor()
        self._keyboard = get_keyboard_listener()

        # Load existing bots
        await self._storage.load()
        count = await self._storage.get_count()
        if count > 0:
            self.console.print(
                f"[dim]📦 Found {count} existing bot(s)[/dim]\n"
            )

        # Initialize Telethon
        try:
            await self._creator.initialize()
        except Exception as e:
            logger.error(f"Telethon initialization failed: {e}")
            self.console.print(f"[bold red]Failed to initialize:[/bold red] {e}")
            return False

        return True

    def _print_header(self) -> None:
        """Print application header."""
        self.console.print(
            Panel.fit(
                "[bold blue]Telegram Bot Farm[/bold blue]\n"
                "[dim]Automated Bot Creation & Reaction System[/dim]",
                border_style="blue",
            ),
            justify="center",
        )
        self.console.print()

    def _print_config_error(self) -> None:
        """Print configuration error message."""
        self.console.print(
            Panel(
                "[bold red]Configuration Error[/bold red]\n\n"
                "Please check your .env file:\n"
                "• API_ID must be set\n"
                "• API_HASH must be set\n"
                "• CHANNEL_ID must be an integer\n\n"
                "[yellow]Copy .env.example to .env and fill in your values.[/yellow]",
                border_style="red",
            )
        )

    async def shutdown(self) -> None:
        """Clean shutdown of all components."""
        logger.info("Shutting down...")

        if self._creator:
            await self._creator.close()

        if self._reactor:
            await self._reactor.stop_all()

        if self._keyboard:
            self._keyboard.stop()

    def _on_esc_pressed(self) -> None:
        """Handle ESC key press during creation."""
        if self._creator:
            self._creator.stop()

    async def cmd_create(self) -> None:
        """Handle /create command."""
        self.console.print()
        self.console.print("[bold cyan]Bot Creation Mode[/bold cyan]")
        self.console.print("[dim]Press ESC to stop[/dim]")
        self.console.print()

        # Setup keyboard listener
        self._keyboard.reset()  # type: ignore[union-attr]
        self._keyboard.set_callback(self._on_esc_pressed)  # type: ignore[union-attr]
        self._keyboard.start()  # type: ignore[union-attr]

        self._creation_start = time.time()

        try:
            bots = await self._creator.create_bots_continuous()  # type: ignore[union-attr]

            elapsed = time.time() - self._creation_start

            self.console.print()
            self.console.print(
                Panel.fit(
                    "[bold green]Session Complete[/bold green]\n\n"
                    f"📊 [bold]Created:[/bold] {len(bots)} bots\n"
                    f"⏱️  [bold]Duration:[/bold] {format_duration(elapsed)}",
                    border_style="green",
                ),
                justify="center",
            )

            if bots:
                self._print_bots_table(bots, "Newly Created Bots")

        except Exception as e:
            logger.exception("Creation error")
            self.console.print(f"[bold red]Error:[/bold red] {e}")
        finally:
            self._keyboard.stop()  # type: ignore[union-attr]
            await asyncio.sleep(0.3)

        self.console.print()
        self.console.print("[dim]Type a command to continue[/dim]\n")

    async def cmd_list(self) -> None:
        """Handle /list command."""
        if self._keyboard:
            self._keyboard.stop()

        self.console.print()

        bots = await self._storage.get_all()

        if not bots:
            self.console.print(
                Panel(
                    "[yellow]No bots found.[/yellow]\n"
                    "Use [bold]/create[/bold] to create bots.",
                    border_style="yellow",
                )
            )
            return

        self._print_bots_table(bots, f"All Bots ({len(bots)} total)")

    def _print_bots_table(
        self, bots: list[dict[str, Any]], title: str
    ) -> None:
        """
        Print bots in a formatted table.

        Args:
            bots: List of bot dictionaries.
            title: Table title.
        """
        table = Table(
            title=title,
            show_header=True,
            header_style="bold magenta",
            border_style="blue",
        )
        table.add_column("No.", style="cyan", width=5)
        table.add_column("Name", style="green")
        table.add_column("Username", style="yellow")
        table.add_column("Token", style="dim")
        table.add_column("Created", style="white")

        for i, bot in enumerate(bots, 1):
            table.add_row(
                str(i),
                bot["name"],
                f"@{bot['username']}",
                truncate_token(bot["token"]),
                bot["created_at"],
            )

        self.console.print(table)

    async def cmd_react(self) -> None:
        """Handle /react command."""
        if self._keyboard:
            self._keyboard.stop()

        self.console.print()
        self.console.print("[bold cyan]Starting Reaction System[/bold cyan]")
        self.console.print()

        bots_data = await self._reactor.load_bots()  # type: ignore[union-attr]

        if not bots_data:
            self.console.print(
                Panel(
                    "[yellow]No bots found.[/yellow]\n"
                    "Use [bold]/create[/bold] first.",
                    border_style="yellow",
                )
            )
            return

        self.console.print(f"📦 Loaded {len(bots_data)} bot(s)")
        self.console.print(f"📺 Channel: [bold]{settings.channel_id}[/bold]")
        self.console.print()

        success, count = await self._reactor.start_all()  # type: ignore[union-attr]

        if success:
            self.console.print(
                Panel(
                    f"[bold green]✅ Started {count} bot(s)[/bold green]\n\n"
                    "[dim]Monitoring channel for new posts.\n"
                    "Reactions will appear after 0.8-6.5 seconds.[/dim]",
                    border_style="green",
                )
            )
        else:
            self.console.print(
                Panel(
                    "[bold red]Failed to start[/bold red]",
                    border_style="red",
                )
            )

    async def cmd_help(self) -> None:
        """Display help information."""
        help_text = Text()
        help_text.append("\nCommands:\n\n", style="bold cyan")
        help_text.append("  /create  ", style="bold green")
        help_text.append("Create bots (ESC to stop)\n", style="dim")
        help_text.append("  /list    ", style="bold green")
        help_text.append("Show all bots\n", style="dim")
        help_text.append("  /react   ", style="bold green")
        help_text.append("Start reaction system\n", style="dim")
        help_text.append("  /help    ", style="bold green")
        help_text.append("Show this help\n", style="dim")
        help_text.append("  /exit    ", style="bold green")
        help_text.append("Exit application\n", style="dim")

        self.console.print(Panel(help_text, border_style="blue", title="Help"))

    async def run_command(self, command: str) -> bool:
        """
        Execute a command.

        Args:
            command: Command string to execute.

        Returns:
            True to continue loop, False to exit.
        """
        cmd = command.strip().lower().lstrip("/")

        if cmd == "create":
            await self.cmd_create()
        elif cmd == "list":
            await self.cmd_list()
        elif cmd == "react":
            await self.cmd_react()
        elif cmd in ("help", "h", "?"):
            await self.cmd_help()
        elif cmd in ("exit", "quit", "q"):
            self.console.print("\n[bold yellow]Goodbye! 👋[/bold yellow]")
            return False
        elif cmd:
            self.console.print(
                f"[bold red]Unknown command:[/bold red] {command}"
            )
            self.console.print("[dim]Type /help for commands[/dim]")

        return True

    async def run_loop(self) -> None:
        """Run the main command loop."""
        self.console.print()
        self.console.print(
            "[dim]Type a command (or /help)[/dim]"
        )
        self.console.print()

        while True:
            try:
                # Stop keyboard listener before input
                if self._keyboard:
                    self._keyboard.stop()
                    await asyncio.sleep(0.5)

                # Get command
                command = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: input("> ").strip()
                )

                # Execute
                if not await self.run_command(command):
                    break

            except KeyboardInterrupt:
                self.console.print(
                    "\n[yellow]Interrupted. Type /exit to quit.[/yellow]"
                )
            except EOFError:
                break
            except Exception as e:
                logger.exception("Loop error")
                self.console.print(f"[red]Error: {e}[/red]")
                await asyncio.sleep(0.5)

        await self.shutdown()
