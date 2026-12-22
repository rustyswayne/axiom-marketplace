---
name: python-quality
description: Python code quality standards, linting rules, coding patterns, and testing guidelines. Activates for Python projects and .py files.
---

# Python Code Quality Skill

This skill provides comprehensive guidance on Python code quality, tooling, coding patterns, and testing standards.

## Standard Tools

- **ruff**: Linting, import sorting, and formatting (fast, single tool replacing black, flake8, isort)
- **flake8-clean-block**: Flake8 plugin for detecting unnecessary and empty code blocks
- **pyright**: Static type checking (the one type checker; every command and rule here assumes it)
- **pytest** with **pytest-cov**: Test discovery, execution, and coverage

---

## Coding Patterns

### Class Structure

- **Single responsibility:** Each class should have one reason to change
- **Composition over inheritance:** Prefer composition for code reuse
- **Avoid anemic classes:** Classes should encapsulate behavior, not just data
- **Clear initialization:** `__init__` should be simple and focus on setup
- **No public mutable fields on behavioral classes:** Do not expose bare public class or instance attributes. Keep the backing field protected (`_name`) and expose it through a read-only `@property` (no setter). This applies to service/strategy/registry-style classes (e.g. a matcher's detector list, a discriminator constant). **Exception:** frozen `@dataclass` and `pydantic` value types — their fields *are* the public, read-only contract (see Value Objects below); don't wrap those in properties.
- **Consistent member ordering:** Define class members in this order:
  1. Class-level constants and class variables
  2. `__init__`
  3. Public properties
  4. Protected properties (`_property`)
  5. Static public methods
  6. Public instance methods
  7. Protected methods (`_method`)
  8. Private methods (`__method`) — always last

```python
# Good: Clear responsibility
class UserRepository:
    def get_by_id(self, user_id: int) -> User:
        pass

# Bad: Mixed concerns
class UserService:
    def get_user(self, user_id: int) -> dict:
        # database query AND validation AND formatting
        pass
```

### File Organization

- **Do not mix classes and standalone functions in one file:** A module should define *either* classes *or* module-level functions, not both. Put dataclasses/value types and exceptions in class-only modules (e.g. `models.py`, `exceptions.py`); put procedural helpers in function-only modules (e.g. `formatting.py`, `local_checks.py`). Module-level constants/regex are fine in either.
- **Name files by functional purpose:** Split large grab-bag modules into smaller files named for what they do (`cards.py`, `detectors.py`, `gather.py`), not generic names (`nodes.py`, `utils.py`).
- **A symbol used by only one caller belongs with that caller** — don't put a single-use helper in its own module; co-locate it or group it with its functional peers.

### Nesting Depth

- **NEVER exceed 1 level of conditional nesting:** Any logic requiring a second level must be extracted to a helper function or expressed as an early return.
- **Use early returns:** Guard at the top of a function — return or raise immediately when a precondition fails.
- **Extract helper functions:** Nested conditions become named predicates (e.g., `def _is_eligible(item: Item) -> bool`).

```python
from typing import Callable

# Bad: Too deeply nested
def process_data(items: list) -> None:
    if items:
        for item in items:
            if item.valid:
                if item.priority > 5:
                    if should_process(item):
                        process(item)

# Good: Flattened with early returns
def process_data(items: list) -> None:
    for item in items:
        if should_process(item):
            process(item)

def should_process(item: object) -> bool:
    return (
        getattr(item, 'valid', False)
        and getattr(item, 'priority', 0) > 5
        and meets_criteria(item)
    )

def meets_criteria(item: object) -> bool:
    return True  # Placeholder

def process(item: object) -> None:
    pass  # Placeholder
```

### File Header

- **`from __future__ import annotations` is mandatory:** Every `.py` file must begin with this import. It enables PEP 563 postponed annotation evaluation, avoids circular-import issues, and is required for forward references.

```python
from __future__ import annotations
```

### Package `__init__.py` Files

- **`__init__.py` is for re-exports only:** Never put implementation code (classes, functions, logic) in an `__init__.py`. Define code in named `.py` modules and expose it through `__init__.py` with explicit imports.
- **Name modules after what they contain:** e.g., a `write/` package's client class lives in `write/client.py`, not `write/__init__.py`.
- **Re-export pattern:**

```python
# Good: write/__init__.py
from __future__ import annotations

from billing.invoices.write.client import (
    InvoiceClient,
    InvoiceRef,
    InvoiceSpec,
    InvoiceWriteError,
)

__all__ = ["InvoiceClient", "InvoiceRef", "InvoiceSpec", "InvoiceWriteError"]
```

```python
# Bad: write/__init__.py
from __future__ import annotations

class StoryAuthorClient:   # implementation code in __init__.py
    ...
```

This keeps `__init__.py` as a stable public surface while allowing internal module restructuring without breaking callers.

### Type Annotations

- **Annotate all function signatures:** Include parameter and return types
- **Use union types for multiple values:** `int | str` instead of multiple overloads when appropriate
- **Prefer specific types:** `list[str]` not `list`
- **Use `Optional[T]` or `T | None`:** Be explicit about nullable values
- **Avoid `Any` when possible:** Use generic types or `TypeVar` for flexibility

```python
# Good: Clear types
def fetch_user(user_id: int) -> User | None:
    pass

def process_items(items: list[str]) -> dict[str, int]:
    pass

# Bad: Vague types
def fetch_user(user_id):
    pass

def process_items(items):
    pass
```

### Interfaces

- **Prefer an ABC over `typing.Protocol` for interface definitions.** Define interfaces as `class IFoo(metaclass=ABCMeta)` with a `__subclasshook__` (not `@abstractmethod`) that accepts any class exposing the required callables. This gives explicit, strict conformance and keeps runtime `issubclass`/`isinstance` structural, while making the team's interfaces greppable and consistent.
- **Name interface definitions with an `I` prefix:** `ILLMClient`, `IDatabricksClient`, `IGitClient`, `IFailureDetector`. Concrete implementations keep their plain names (`CliGitClient`, `DatabricksServingClient`).
- **Concrete implementations must explicitly inherit the interface.** pyright matches ABCs **nominally**, not structurally — unlike `Protocol`, it will reject a class passed where the interface is annotated unless that class inherits the interface. This applies to production implementers **and** any test fake passed where the interface is annotated. Run pyright and fix every reported nominal mismatch by adding the base.
- **Interface method bodies `raise NotImplementedError`** and carry public docstrings (they are public). The `__subclasshook__` is a dunder and takes no docstring. Because the methods are concrete (not `@abstractmethod`), ruff's `B024` fires; suppress it narrowly with `# noqa: B024 - __subclasshook__ ABC, not @abstractmethod`.

```python
from abc import ABCMeta


class ILLMClient(metaclass=ABCMeta):  # noqa: B024 - __subclasshook__ ABC, not @abstractmethod
    """Minimal LLM interface so tests can swap in a fake."""

    @classmethod
    def __subclasshook__(cls, subclass: type) -> bool:
        if cls is not ILLMClient:
            return NotImplemented

        required = ("complete_text",)
        return all(
            any(callable(getattr(klass, name, None)) for klass in subclass.__mro__)
            for name in required
        )

    def complete_text(self, *, system: str, user: str) -> str:
        """Return the model's free-text completion."""
        raise NotImplementedError


class DatabricksServingClient(ILLMClient):  # inherits so pyright matches nominally
    def complete_text(self, *, system: str, user: str) -> str:
        ...
```

### Documentation Standards

- **Docstrings for public APIs only:** All public functions, classes, and methods get a docstring. Protected (`_name`) and private (`__name`) functions/methods must **not** have docstrings — name them well and use a brief inline comment if intent needs explaining.
- **Keep docstrings concise:** One-liner for simple functions, fuller for complex ones
- **Explain the why, not the what:** Code shows what it does; docstring explains why
- **Include type hints in docstring if not in signature:** Use Google or NumPy style consistently

```python
# Good: Clear, concise docstring
def calculate_discount(amount: float, customer_type: str) -> float:
    """Calculate discount based on customer type.
    
    Args:
        amount: The purchase amount in dollars
        customer_type: One of 'standard', 'vip', 'bulk'
        
    Returns:
        The discounted amount
    """
    pass

# Bad: Redundant docstring
def calculate_discount(amount, customer_type):
    """This function calculates the discount."""
    pass
```

### Value Objects: Pydantic or Dataclass (one per library)

A library (package) may use **either** `pydantic.BaseModel` **or** `@dataclass` for its value objects: pick one family and use it consistently, and never intermix the two within a single library. `BaseSettings` (config) and `TypedDict` (LangGraph state) are framework carve-outs that don't count as intermixing.

- **Choose Pydantic when** the type needs runtime boundary validation, JSON Schema (LangChain tools, MLflow signatures), cross-field `model_validator` invariants, or a canonical `model_dump_json()` wire format.
- **A `@dataclass(frozen=True)` library is fine** for internal value carriers needing none of the above.
- **Frozen by default** either way; mutable only when mutation is intrinsic.
- **Avoid generic `dict` or `Any` as value objects:** use your library's model type.

When using Pydantic:

- **Leverage validators:** Use `field_validator` for custom validation logic
- **Document fields:** Use `Field(description=...)` for clarity

```python
# Good: Strict schema with validation
from pydantic import BaseModel, field_validator, Field

class User(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(
        pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$'
    )
    age: int | None = None

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not v.endswith(('.com', '.org')):
            msg = 'Invalid email domain'
            raise ValueError(msg)
        return v

# Bad: No validation
def process_user(user_dict: dict) -> dict:
    return {'id': user_dict['id'], 'name': user_dict['name']}
```

---

## Testing Patterns

### Test Structure

- **One assertion per test when possible:** Each test validates one behavior
- **Descriptive test names:** Name should explain what is being tested
- **AAA Pattern:** Arrange, Act, Assert — organize tests into these three sections
- **Independent tests:** Tests should not depend on each other or order

```python
def test_user_discount_is_calculated_correctly() -> None:
    # Arrange
    user = User(customer_type='vip')

    # Act
    discount = user.calculate_discount(100)

    # Assert
    assert discount == 20, f"Expected 20, got {discount}"
```

### Mocking Policy

- **Boundary-only mocking:** Mock ONLY at boundaries: external systems (HTTP clients, database drivers, file I/O, third-party SDKs) and the project's own interfaces that stand in front of them (a repository or client class). Never mock the class under test or its internal collaborators, such as helpers and domain objects.
- **Don't mock what you're testing:** Test real objects; integration tests that need live infrastructure use `@pytest.mark.integration`.
- **Use `unittest.mock` or `pytest-mock`:** Prefer consistency
- **Verify calls, not just return values:** Ensure side effects happened correctly

```python
from unittest.mock import Mock

# Good: Mock the repository, the boundary in front of the database
def test_user_service_fetches_user() -> None:
    mock_repo = Mock(spec=UserRepository)
    mock_repo.get_by_id.return_value = User(id=1, name='Alice')

    service = UserService(mock_repo)
    user = service.get_user(1)

    assert user.name == 'Alice', "Expected user name 'Alice'"
    mock_repo.get_by_id.assert_called_once_with(1)

# Bad: Over-mocking (avoid this pattern)
# def test_user_service():
#     # Mocking everything makes the test useless
#     pass
```

### Assertion Messages

- **Always include context:** Use `assert x == y, "message"` with meaningful context
- **Explain the expectation:** Why did you expect this value?

```python
# Good: Clear assertion message
assert (
    result == expected
), f"Expected {expected}, got {result} for input {input_data}"

# Bad: No context
assert result == expected
```

### Parametrize for Variations

- **Use `@pytest.mark.parametrize` for multiple inputs:** Avoid copy-paste test code
- **Test edge cases systematically:** Empty inputs, None values, boundary values

```python
import pytest

@pytest.mark.parametrize("amount,expected", [
    (0, 0),
    (10, 1),
    (100, 10),
    (-5, 0),  # edge case
])
def test_calculate_discount(
    amount: float, expected: float
) -> None:
    result = calculate_discount(amount, "standard")
    assert result == expected, f"For {amount}, expected {expected}, got {result}"
```

### Test Discovery

- **Place tests in `tests/` directory or use `test_*.py` naming**
- **Configure `pyproject.toml` for test discovery:**

```toml
[tool.pytest.ini_options]
testpaths = ["tests", "src"]
python_files = "test_*.py"
python_classes = "Test*"
python_functions = "test_*"
```

- **Use markers for test categories:** `slow`, `unit`, `integration`. Register each marker under `markers` in the same table.

### Test Class Grouping

Group all tests for the same function or feature into a class named `Test{Subject}`:

```python
class TestCalculateDiscount:
    def test_vip_customer_gets_20_percent(self) -> None:
        # Arrange
        user = User(customer_type="vip")
        # Act
        discount = user.calculate_discount(100.0)
        # Assert
        assert discount == 20.0, f"Expected 20.0, got {discount}"

    @pytest.mark.parametrize("amount,expected", [(0, 0.0), (10, 1.0), (100, 10.0)])
    def test_various_amounts(self, amount: float, expected: float) -> None:
        result = calculate_discount(amount, "standard")
        assert result == expected, f"For {amount}, expected {expected}, got {result}"
```

Grouping keeps parametrize, shared fixtures, and related assertions co-located and makes pytest output easier to scan.

### Test Coverage

- **75% minimum coverage:** Use `pytest --cov` to measure. Enforce with `--cov-fail-under=75` in `pyproject.toml` `addopts`.
- **Cover happy path and error cases:** Don't just test success scenarios
- **Test edge cases:** Empty inputs, None values, boundary conditions, large datasets

---

## Common Linting Rules

### Ruff Rules (and how to fix them)

| Rule | Issue | Fix |
|------|-------|-----|
| `E501` | Line too long (>88 chars) | Run `ruff format` or manually split line |
| `F401` | Unused import | Remove the import or use it. To keep one on purpose, re-export it (`__all__` or `import x as x`) or add `# noqa: F401`; a `_` prefix does not silence it |
| `F841` | Unused variable | Remove or use it; prefix with `_` if intentional |
| `B006` | Mutable default argument | Use `None` as default, initialize in function body |
| `E303` | Too many blank lines | Remove extra blank lines |
| `C901` | Function too complex | Extract smaller functions or simplify logic |
| `W292` | No newline at end of file | Add newline to EOF |
| `F811` | Redefined name | Check for duplicate function/variable names |

### Flake8-Clean-Block Rules (and how to fix them)

**flake8-clean-block** detects unnecessary and empty code blocks:

| Rule | Issue | Fix |
|------|-------|-----|
| `CBK001` | Empty code block (except, finally, else) | Remove unnecessary block or add meaningful code |
| `CBK002` | Unnecessary nested block | Flatten or restructure code |
| `CBK003` | Unused exception handler | Remove or handle the exception properly |

Examples of violations and fixes:

```python
# Bad: Empty except block
try:
    risky_operation()
except Exception:  # CBK001: Empty block
    pass

# Good: Handle it, so the block does something
try:
    risky_operation()
except SpecificException:
    logger.debug("risky_operation failed; expected in some cases", exc_info=True)

# Bad: Unnecessary nested block
if condition:
    if nested_condition:
        do_something()

# Good: Flatten with and
if condition and nested_condition:
    do_something()
```

### Type Checking (Pyright)

| Issue | Fix |
|-------|-----|
| Missing type hint | Add type annotation to function signature |
| Incompatible types | Ensure variable type matches usage |
| Optional type | Use `Optional[T]` or `T \| None` in signature |
| `Any` type | Replace `Any` with specific type or generic `TypeVar` |

### Example: Fixing Common Issues

```python
# Before: Multiple linting and type issues
def process_users(users=[]) -> None:  # B006: mutable default
    for user in users:
        name = user.get('name')  # F841: unused variable
        if not user.get('active'):  # Missing type hints
            continue
        print(user)


# After: Fixed (all linting issues resolved)
def process_users(users: list[dict] | None = None) -> None:
    if users is None:
        users = []
    for user in users:
        if user.get('active'):
            print(user)
```

---

## Quality Tool Workflows

Run every tool through the repo's own virtual environment, so the versions match the repo's pins. In the commands below, `<venv-python>` is `.\.venv\Scripts\python` on Windows and `./.venv/bin/python` on macOS and Linux. A repo with no `.venv` can use `uv run python` instead.

### Pre-Push Checklist

Run all checks before every push:

```bash
# 1. Lint
<venv-python> -m ruff check .
# 2. Format check
<venv-python> -m ruff format --check .
# 3. Clean block check
<venv-python> -m flake8 .
# 4. Type check
<venv-python> -m pyright
# 5. Tests with coverage
<venv-python> -m pytest --cov --cov-fail-under=75
```

All five must pass.

### Check Code Quality
```bash
# Linting
<venv-python> -m ruff check .

# Formatting check
<venv-python> -m ruff format --check .

# Type checking
<venv-python> -m pyright
```

### Fix Code Quality Issues
```bash
# Auto-format
<venv-python> -m ruff format .

# Auto-fix linting issues
<venv-python> -m ruff check --fix .

# Verify types
<venv-python> -m pyright
```

### Setup Quality Tools
1. Ensure `pyproject.toml` declares dev tools under `[project.optional-dependencies].dev`:
   ```toml
   [project.optional-dependencies]
   dev = ["ruff", "flake8", "flake8-clean-block", "pyright", "pytest", "pytest-cov"]
   ```
2. Install tools via virtual environment: `<venv-python> -m pip install -e ".[dev]"`
3. Configure in `pyproject.toml`: `[tool.ruff]`, `[tool.pyright]`, `[tool.pytest.ini_options]`
4. Optionally set up pre-commit hooks

---

## Configuration Files

- **`pyproject.toml`** — Main configuration for ruff, pyright, and pytest
- **`.ruff.toml` or `ruff.toml`** — Ruff-specific config (overrides pyproject.toml)
- **`pyrightconfig.json`** — Pyright settings, if the repo keeps them out of `pyproject.toml`

---

## Best Practices

1. **Run checks before committing** — Use pre-commit hooks
2. **Fix auto-fixable issues first** — Let tools do the work (ruff, formatting)
3. **Address type errors early** — Types prevent runtime bugs
4. **Don't disable rules without reason** — Each rule has a purpose; document exceptions
5. **Use inline ignores sparingly** — `# noqa:`, `# type: ignore` should be rare and justified
6. **Keep config in pyproject.toml** — Single source of truth
7. **Update tools regularly** — Especially ruff and type checkers

---

## Resources

- **Ruff Documentation:** https://docs.astral.sh/ruff/
- **Pyright Documentation:** https://microsoft.github.io/pyright/
- **PEP 8 Style Guide:** https://peps.python.org/pep-0008/
- **Python Type Hints (PEP 484):** https://peps.python.org/pep-0484/
- **Pytest Documentation:** https://docs.pytest.org/
- **Pydantic Documentation:** https://docs.pydantic.dev/

---

## Project-Specific Customization

If your project has a more detailed `python-quality` skill or additional guidelines, load that skill for project-specific patterns and configurations.
