"""Utility functions and decorators for the Match-3 Solver.

This module provides helper utilities including performance timing decorators.
"""

import time
from typing import Any, Callable, TypeVar
from functools import wraps

F = TypeVar('F', bound=Callable[..., Any])


def execution_time_wrapper(func: F) -> F:
    """Decorator to measure and print function execution time.

    Args:
        func: The function to wrap.

    Returns:
        Wrapped function that prints execution time when called.

    Example:
        @execution_time_wrapper
        def slow_function():
            time.sleep(1)
    """
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        print(f"{func.__name__}: {end_time - start_time:.4f} seconds")
        return result
    return wrapper  # type: ignore
