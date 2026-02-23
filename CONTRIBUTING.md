# Contributing to Telegram Bot Farm

Thank you for considering contributing to this project! Here's how you can help.

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Keep discussions on-topic

## Getting Started

1. **Fork the repository**
2. **Clone your fork:**
   ```bash
   git clone https://github.com/issac1422/telegram-reaction-farm.git
   cd telegram-bot-farm
   ```

3. **Set up development environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate  # Windows
   
   pip install -e ".[dev]"
   ```

4. **Create a branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Guidelines

### Code Style

- Follow **PEP 8** for Python code style
- Use **Black** for formatting (line length: 100)
- Use **Ruff** for linting
- Add **type hints** to all functions
- Write **Google-style docstrings**

### Testing

- Write tests for new features
- Ensure all tests pass: `pytest tests/`
- Maintain good code coverage

### Commits

- Write clear, descriptive commit messages
- Use present tense ("Add feature" not "Added feature")
- Reference issues when applicable

Example:
```
feat: add custom emoji support for reactions

- Add REACTION_EMOJIS config option
- Update reactor.py to use custom emojis
- Add tests for emoji selection

Closes #42
```

## Pull Request Process

1. **Ensure your code is formatted:**
   ```bash
   black src/ tests/
   ruff check src/ tests/
   mypy src/
   ```

2. **Run tests:**
   ```bash
   pytest tests/ -v
   ```

3. **Update documentation** if you change behavior

4. **Submit PR:**
   - Link to related issues
   - Describe what your changes do
   - Include testing steps if applicable

5. **Code review:**
   - Be patient with review times
   - Address feedback promptly
   - Keep discussions professional

## Reporting Bugs

Use the GitHub issue template and include:

- Python version
- OS and version
- Steps to reproduce
- Expected vs actual behavior
- Logs or error messages

## Feature Requests

Before submitting:

- Check existing issues for duplicates
- Ensure it aligns with project goals
- Describe the use case clearly

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Questions?** Open an issue or start a discussion!
