# Code documentation standard

This standard applies to new code and to existing code as it is touched during maintenance.

## Module header
Every Python module should have a short docstring that says what it owns and what it deliberately does not own.

Example:
```python
"""Measure text and convert shaped glyph runs into layout dimensions.

This module owns text measurement. It does not paint glyphs to the screen.
"""
```

## Public function
Explain the purpose, important parameters, return value and side effects.

```python
def clamp_opacity(value: float) -> float:
    """Keep an opacity value inside the supported 0-to-1 range.

    Args:
        value: Requested opacity.

    Returns:
        A finite opacity between 0.0 and 1.0.

    Raises:
        ValueError: If the value is not finite.
    """
```

## Comments
Write comments for reasons, invariants, tricky algorithms and platform constraints. Do not write comments that merely translate a line of code into English.

Good: `# Keep the shadow outside the clipped content so it is not cut off.`

Bad: `# Add one to count.` above `count += 1`.

## Refactoring existing code
When a file is edited:
1. Clarify the module and public API docstrings.
2. Rename unclear local variables where safe.
3. Add types to unclear boundaries.
4. Split long functions only when responsibilities are separable.
5. Add tests before changing behavior.
6. Keep the diff focused and preserve public imports.

Do not perform a repository-wide automated rewrite of comments or names without review.
