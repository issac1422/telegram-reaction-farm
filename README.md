# Telegram Bot Farm

> **Automated Telegram bot creation and smart reaction system with a beautiful terminal interface.**

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code Style](https://img.shields.io/badge/code%20style-black-black.svg)](https://github.com/psf/black)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20Farm-blue.svg)](https://telegram.org/)

---

## Features

- **Automated Bot Creation** - Create unlimited Telegram bots via @BotFather with a single command
- **Smart Reaction System** - Bots automatically react to channel posts with random emojis
- **Beautiful Terminal UI** - Rich-based interface with tables, panels, and progress indicators
- **ESC Key Control** - Press ESC to stop bot creation instantly
- **Persistent Storage** - All bots saved to JSON for easy management
- **Secure by Design** - Session files and tokens never leave your machine
- **Async Architecture** - Built with asyncio for high-performance concurrent operations
- **Rate Limit Handling** - Automatic FloodWait management and graceful error handling

---

## Requirements

- Python 3.11 or higher
- Telegram API credentials (from [my.telegram.org](https://my.telegram.org))
- A Telegram channel where you have admin rights (for reactions)

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/issac1422/telegram-reaction-farm.git
cd telegram-bot-farm
```

### 2. Install Dependencies

```bash
# Using pip
pip install -r requirements.txt

# Or using uv (faster)
uv pip install -r requirements.txt

# Or install as package
pip install -e .
```

### 3. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
```

**Get your API credentials:**
1. Visit [https://my.telegram.org/apps](https://my.telegram.org/apps)
2. Log in with your phone number
3. Create a new application
4. Copy `API_ID` and `API_HASH` to your `.env` file

**Get your Channel ID:**
1. Add [@RawDataBot](https://t.me/RawDataBot) to your channel
2. Post any message
3. The bot will show you the channel ID (starts with `-100`)
4. Copy it to `CHANNEL_ID` in your `.env`

### 4. Run the Application

```bash
python -m botfarm

# Or if installed as package
botfarm
```

---

## 📖 Usage

Once started, you'll see an interactive command prompt. Available commands:

| Command | Description |
|---------|-------------|
| `/create` | Start creating bots continuously. Press **ESC** to stop. |
| `/list` | Display all created bots in a formatted table. |
| `/react` | Start all bots as reaction monitors for your channel. |
| `/help` | Show available commands. |
| `/exit` | Exit the application gracefully. |

### Creating Bots

```
> /create

Starting Bot Creation Mode
Press ESC to stop creation

🤖 Starting continuous bot creation...

✅ Created: AutoReactBot_7482 (@reactbot_7f3k9p_bot)
✅ Created: AutoReactBot_3921 (@reactbot_8h2m5n_bot)
...

⚠️  ESC key detected!

╭────────────────────────────────────╮
│ Creation Session Complete          │
│ 📊 Total bots created: 5           │
│ ⏱️  Time taken: 2 minutes 34 seconds│
╰────────────────────────────────────╯
```

### Starting Reactions

```
> /react

Starting Reaction System...

📦 Loaded 5 bot(s) from storage
📺 Target Channel: -1001234567890

✅ Reaction system started successfully with 5 bots!
Bots are now monitoring the channel for new posts.
```

---

## ⚠️ Important Warnings

### Telegram Terms of Service

⚠️ **Use this tool responsibly.** Misuse may result in:
- Bot bans by Telegram
- Account restrictions
- Channel penalties

**Best Practices:**
- Don't create too many bots too quickly (Telegram has rate limits)
- Don't use for spam or malicious purposes
- Keep bot tokens secure and private
- Respect Telegram's [Terms of Service](https://telegram.org/tos)

### Rate Limits

- Bot creation: ~5-10 bots per minute (FloodWait handled automatically)
- Reactions: Add random delays (default: 0.8-6.5 seconds)
- Don't run 24/7 without breaks

---

## 🏗️ Architecture

```
src/botfarm/
├── __init__.py      # Package initialization
├── __main__.py      # Entry point
├── cli.py           # Interactive CLI with Rich UI
├── config.py        # Pydantic-based configuration
├── creator.py       # BotFather automation (Telethon)
├── keyboard.py      # ESC key listener
├── reactor.py       # Reaction bots (aiogram)
├── storage.py       # JSON-based bot storage
└── utils.py         # Utility functions
```

### Tech Stack

- **Telethon** - User client for BotFather automation
- **aiogram 3.x** - Bot framework for reaction handling
- **Pydantic** - Type-safe configuration management
- **Rich** - Beautiful terminal UI
- **Loguru** - Modern logging
- **pynput** - Cross-platform keyboard listening

---

## 🔧 Configuration

All settings are in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `API_ID` | Telegram API ID | Required |
| `API_HASH` | Telegram API Hash | Required |
| `CHANNEL_ID` | Target channel for reactions | Required |
| `BOT_NAME_PREFIX` | Prefix for auto-generated bot names | `AutoReactBot` |
| `REACTION_DELAY_MIN` | Minimum delay before reacting (sec) | `0.8` |
| `REACTION_DELAY_MAX` | Maximum delay before reacting (sec) | `6.5` |
| `BOT_CREATION_DELAY` | Delay between bot creations (sec) | `5.0` |
| `REACTION_EMOJIS` | Available reaction emojis | 👍,❤️,🔥,😍,👏,🎉,💯,😱,🤩 |

---

## Docker Support

### Build and Run

```bash
# Build the image
docker build -t telegram-bot-farm .

# Run with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f
```

### docker-compose.yml

```yaml
version: '3.8'
services:
  botfarm:
    build: .
    env_file: .env
    volumes:
      - ./data:/app/data  # Persist bots.json and sessions
    stdin_open: true
    tty: true
```

---

## Development

### Setup Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dev dependencies
pip install -e ".[dev]"
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type checking
mypy src/

# Run tests
pytest tests/
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) first.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## Acknowledgments

- [Telethon](https://github.com/LonamiWebs/Telethon) - Amazing Telegram client library
- [aiogram](https://github.com/aiogram/aiogram) - Modern Telegram Bot API framework
- [Rich](https://github.com/Textualize/rich) - Beautiful terminal UI library

---

## Support

- **Issues:** [GitHub Issues](https://github.com/yourusername/telegram-bot-farm/issues)
- **Discussions:** [GitHub Discussions](https://github.com/yourusername/telegram-bot-farm/discussions)

---

<div align="center">

**Made with ❤️ by Issac**

[⬆ Back to Top](#-telegram-bot-farm)

</div>
