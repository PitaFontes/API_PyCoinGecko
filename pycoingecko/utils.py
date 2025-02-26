import asyncio
from functools import wraps
from typing import Any, Callable, Union


def func_args_preprocessing(func: Callable) -> Callable:
    """Return function that converts list input arguments to comma-separated strings"""

    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        args, kwargs = process_args(*args, **kwargs)
        return await func(*args, **kwargs)

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        args, kwargs = process_args(*args, **kwargs)
        return func(*args, **kwargs)

    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper


def process_args(*args: tuple, **kwargs: dict) -> tuple:
    processed_args = tuple(arg_preprocessing(arg) for arg in args)
    processed_kwargs = {k: arg_preprocessing(v) for k, v in kwargs.items()}
    return processed_args, processed_kwargs


def arg_preprocessing(value: Any) -> Union[str, Any]:
    """Return the values of an argument after preprocessing"""
    # check if arg is list and convert it to comma-separated string
    if isinstance(value, list):
        value = ",".join(map(str, value))
    # check if arg is boolean and convert it to string
    elif isinstance(value, bool):
        value = str(value).lower()
    return value


def get_comma_separated_values(values):
    """Return the values as a comma-separated string"""

    # Make sure values is a list or tuple
    if not isinstance(values, list) and not isinstance(values, tuple):
        values = [values]

    return ",".join(values)
