# Contributing to AWS Cleanup Application

We love your input! We want to make contributing to this project as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

### Pull Requests

Pull requests are the best way to propose changes to the codebase. We actively welcome your pull requests:

1. Fork the repo and create your branch from `main`.
2. If you've added code that should be tested, add tests.
3. If you've changed APIs, update the documentation.
4. Ensure the test suite passes.
5. Make sure your code lints.
6. Issue that pull request!

### Development Setup

1. Fork and clone the repository
```bash
git clone https://github.com/yourusername/aws-cleanup-app.git
cd aws-cleanup-app
```

2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install development dependencies
```bash
pip install -r deployment/requirements.txt
pip install pytest pytest-cov black flake8
```

4. Run tests to ensure everything works
```bash
pytest
```

### Code Style

We use several tools to maintain code quality:

- **Black** for code formatting
- **Flake8** for linting
- **pytest** for testing

Before submitting a pull request, please run:

```bash
# Format code
black aws_cleanup_app/

# Check linting
flake8 aws_cleanup_app/

# Run tests
pytest
```

### Commit Messages

We follow conventional commit format for clear history:

- `feat: add new feature`
- `fix: bug fix`
- `docs: documentation changes`
- `style: formatting changes`
- `refactor: code refactoring`
- `test: adding tests`
- `chore: maintenance tasks`

Examples:
```
feat: add AWS activity logging dashboard
fix: resolve user authentication issue
docs: update deployment guide
```

## Any contributions you make will be under the MIT Software License

When you submit code changes, your submissions are understood to be under the same [MIT License](LICENSE) that covers the project.

## Report bugs using GitHub Issues

We use GitHub issues to track public bugs. Report a bug by [opening a new issue](https://github.com/yourusername/aws-cleanup-app/issues).

### Bug Report Template

**Great Bug Reports** tend to have:

- A quick summary and/or background
- Steps to reproduce
  - Be specific!
  - Give sample code if you can
- What you expected would happen
- What actually happens
- Notes (possibly including why you think this might be happening, or stuff you tried that didn't work)

### Feature Request Template

**Great Feature Requests** include:

- A clear and descriptive title
- A detailed description of the proposed feature
- Use case or motivation for the feature
- Possible implementation approach
- Any alternatives considered

## Development Guidelines

### Project Structure

When adding new features, follow the existing project structure:

```
aws_cleanup_app/
├── controllers/     # Route handlers
├── models/         # Data models and business logic
├── services/       # External service integrations
├── templates/      # HTML templates
├── static/         # CSS, JS, images
└── utils/          # Utility functions
```

### Adding New Features

1. **Controllers**: Add new routes in appropriate controller files
2. **Models**: Add data models in the `models/` directory
3. **Templates**: Follow the existing template structure
4. **Services**: Add external integrations in `services/`
5. **Tests**: Add tests for new functionality

### Security Considerations

When contributing, please consider:

- Input validation and sanitization
- Authentication and authorization
- Secure handling of AWS credentials
- Protection against common web vulnerabilities (XSS, CSRF, etc.)

### Documentation

- Update README.md for significant changes
- Add docstrings to new functions and classes
- Update deployment documentation if needed
- Add examples for new features

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=aws_cleanup_app

# Run specific test file
pytest tests/test_auth.py

# Run tests in verbose mode
pytest -v
```

### Writing Tests

- Write tests for new features
- Maintain good test coverage
- Use descriptive test names
- Include both positive and negative test cases

### Test Structure

```python
def test_feature_name_should_do_something():
    # Arrange
    setup_test_data()
    
    # Act
    result = function_under_test()
    
    # Assert
    assert result == expected_value
```

## Release Process

1. Update version numbers
2. Update CHANGELOG.md
3. Create a release on GitHub
4. Update deployment documentation if needed

## Questions?

Don't hesitate to ask questions by:
- Opening an issue
- Starting a discussion
- Reaching out to maintainers

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
