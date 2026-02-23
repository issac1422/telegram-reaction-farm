"""
Keyboard listener for ESC key detection.

Provides cross-platform background key listening using pynput
with fallbacks for different operating systems.
"""

from __future__ import annotations

import sys
import threading
import time
from typing import Callable

from loguru import logger

# Try pynput first (preferred method)
try:
    from pynput import keyboard

    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False
    logger.warning("pynput not available, using fallback key detection")

# Windows-specific fallback
if sys.platform == "win32":
    try:
        import msvcrt

        MSVCRT_AVAILABLE = True
    except ImportError:
        MSVCRT_AVAILABLE = False
else:
    MSVCRT_AVAILABLE = False


class ESCKeyListener:
    """
    Background thread listener for ESC key presses.

    Uses pynput when available, with platform-specific fallbacks
    for Windows (msvcrt) and Unix (termios). Designed to not
    interfere with standard input operations.

    Attributes:
        on_esc_press: Callback function invoked when ESC is pressed.
    """

    def __init__(self, on_esc_press: Callable[[], None] | None = None) -> None:
        """
        Initialize the ESC key listener.

        Args:
            on_esc_press: Optional callback function to invoke when
                ESC is pressed.
        """
        self._on_esc_press = on_esc_press
        self._pynput_listener: keyboard.Listener | None = None
        self._running = False
        self._thread: threading.Thread | None = None
        self._esc_pressed = False

    def _on_pynput_press(self, key: keyboard.Key | keyboard.KeyCode) -> None:
        """
        Handle key press events from pynput.

        Args:
            key: The key that was pressed.
        """
        try:
            if key == keyboard.Key.esc:
                self._handle_esc_press()
        except Exception:
            logger.exception("Error in pynput key handler")

    def _handle_esc_press(self) -> None:
        """Handle ESC key press event."""
        self._esc_pressed = True
        logger.warning("ESC key pressed")

        if self._on_esc_press:
            try:
                self._on_esc_press()
            except Exception:
                logger.exception("Error in ESC callback")

    def _windows_key_listener(self) -> None:
        """Windows-specific key listener using msvcrt."""
        while self._running:
            try:
                if msvcrt.kbhit():
                    key = msvcrt.getch()
                    if key == b"\x1b":  # ESC
                        self._handle_esc_press()
            except Exception:
                logger.debug("Error in Windows key listener")
            time.sleep(0.05)

    def _unix_key_listener(self) -> None:
        """Unix-specific key listener using termios."""
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        try:
            tty.setraw(fd)
            while self._running:
                try:
                    char = sys.stdin.read(1)
                    if char == "\x1b":  # ESC
                        self._handle_esc_press()
                except Exception:
                    logger.debug("Error in Unix key listener")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    def start(self) -> None:
        """Start the keyboard listener in a background thread."""
        if self._running:
            return

        self._esc_pressed = False
        self._running = True

        if PYNPUT_AVAILABLE:
            self._pynput_listener = keyboard.Listener(
                on_press=self._on_pynput_press
            )
            self._pynput_listener.start()
            logger.debug("Started pynput keyboard listener")
        elif sys.platform == "win32" and MSVCRT_AVAILABLE:
            self._thread = threading.Thread(
                target=self._windows_key_listener, daemon=True
            )
            self._thread.start()
            logger.debug("Started Windows msvcrt keyboard listener")
        else:
            self._thread = threading.Thread(
                target=self._unix_key_listener, daemon=True
            )
            self._thread.start()
            logger.debug("Started Unix termios keyboard listener")

    def stop(self) -> None:
        """Stop the keyboard listener and release resources."""
        self._running = False

        if self._pynput_listener:
            try:
                self._pynput_listener.stop()
            except Exception:
                logger.debug("Error stopping pynput listener")
            self._pynput_listener = None

        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None

        time.sleep(0.1)  # Allow resources to release
        logger.debug("Keyboard listener stopped")

    def reset(self) -> None:
        """Reset the listener state for reuse."""
        self.stop()
        time.sleep(0.2)
        self._esc_pressed = False
        logger.debug("Keyboard listener reset")

    @property
    def was_pressed(self) -> bool:
        """Check if ESC was pressed."""
        return self._esc_pressed

    def set_callback(self, callback: Callable[[], None]) -> None:
        """
        Set the callback function for ESC press.

        Args:
            callback: Function to call when ESC is pressed.
        """
        self._on_esc_press = callback


# Global listener instance (singleton)
_listener_instance: ESCKeyListener | None = None


def get_keyboard_listener() -> ESCKeyListener:
    """
    Get or create the global keyboard listener instance.

    Returns:
        ESCKeyListener singleton instance.
    """
    global _listener_instance
    if _listener_instance is None:
        _listener_instance = ESCKeyListener()
    return _listener_instance


def reset_keyboard_listener() -> None:
    """
    Reset the global keyboard listener instance.

    Used primarily for testing purposes.
    """
    global _listener_instance
    if _listener_instance:
        _listener_instance.stop()
    _listener_instance = None
