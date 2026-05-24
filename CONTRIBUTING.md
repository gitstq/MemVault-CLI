# Contributing to MemVault-CLI

Thank you for your interest in contributing to MemVault-CLI! 🎉

## Development Setup

```bash
# Clone the repository
git clone https://github.com/gitstq/MemVault-CLI.git
cd MemVault-CLI

# Install in development mode
pip install -e .

# Run tests
python -m pytest tests/
```

## How to Contribute

### Reporting Bugs
- Open a GitHub Issue with a clear description of the bug
- Include steps to reproduce, expected behavior, and actual behavior
- Specify your OS, Python version, and MemVault-CLI version

### Suggesting Features
- Open a GitHub Issue with the `[Feature Request]` prefix
- Describe the use case and expected behavior

### Submitting Pull Requests
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with clear commit messages
4. Add tests for new functionality
5. Ensure all tests pass (`python -m pytest tests/`)
6. Submit a Pull Request

## Code Style
- Follow PEP 8
- Use type hints
- Add docstrings to public functions and classes
- Keep functions focused and small

## Commit Message Convention
- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test additions/updates
- `chore:` Maintenance tasks
