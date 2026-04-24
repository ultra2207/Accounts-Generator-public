from __future__ import annotations  # This enables forward references

import functools
import inspect
import os
import sys
from pathlib import Path
from collections.abc import Sized
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any, Callable, Dict, Optional, Tuple

from loguru import logger

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

# Only import Logger during type checking, not at runtime
if TYPE_CHECKING:
    import loguru

# Context variable to track the current logging context
current_logging_context: ContextVar[Optional[str]] = ContextVar(
    "logging_context", default=None
)


# Function to calculate padding needed for right alignment
def format_with_padding(record: Any) -> None:
    # Get terminal width for right-aligning file info
    try:
        terminal_width: int = os.get_terminal_size().columns
    except OSError:
        # Fallback when stdout is not connected to a terminal (e.g., in Streamlit)
        terminal_width = 80
    # Use file.name instead of name for __main__
    module_name: str = (
        record["file"].name if record["name"] == "__main__" else record["name"]
    )

    # Extract the components we'll use in our format
    level: str = record["level"].name
    time_str: str = record["time"].strftime("%I:%M:%S %p")
    message: str = record["message"]
    function_name: str = record["function"]
    line: int = record["line"]

    file_info: str = f"{module_name}:{function_name}:{line}"

    # Calculate visible length of the content before file_info
    base_content: str = f"{level} | {time_str} | {message} "
    padding_needed: int = max(2, terminal_width - len(base_content) - len(file_info))

    # Return the padding as extra data
    record["extra"]["padding"] = " " * padding_needed
    record["extra"]["module_name"] = (
        module_name  # Add logging context information - always set it to avoid KeyError
    )
    context: Optional[str] = current_logging_context.get()
    record["extra"]["logging_context"] = context or ""

    return None


# Remove default handler
logger.remove()

# Add custom handler with padding and desired format for console
logger.configure(patcher=format_with_padding)
# Just change your console handler to stderr:
logger.add(
    sys.stderr,  # This single change should fix the issue
    colorize=True,
    format="<level>{level}</level> | <green>{time:hh:mm:ss A}</green> | <level>{message}</level>{extra[padding]}<cyan>{extra[module_name]}</cyan><white>:</white><cyan>{function}</cyan><white>:</white><cyan>{line}</cyan>",
    enqueue=True,
)


ROOT_DIR = Path(__file__).resolve().parents[1]
# Base log directory
LOG_DIR: str = str(ROOT_DIR / "utils" / "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Keep the main app.log for general logging
logger.add(
    f"{LOG_DIR}/consolidated_logs/app.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {message} | module={extra[module_name]} function={function} line={line} | context={extra[logging_context]}",
    rotation="50 GB",
    retention="3 months",
    enqueue=True,
)

# Dictionary to track added module handlers to avoid duplicates
_module_handlers: Dict[str, int] = {}


def get_custom_logger(
    module_name: Optional[str] = None, set_context: bool = True
) -> loguru.Logger:
    """
    Get a logger configured for a specific module.
    If no module_name is provided, it will auto-detect from the calling file.
    If set_context is True, this module becomes the logging context for subsequent calls.
    """
    if module_name is None:
        # Auto-detect module name from the calling file
        frame = inspect.currentframe()
        if frame is None or frame.f_back is None:
            raise RuntimeError("Could not determine calling frame")

        caller_frame = frame.f_back

        file_path: str = caller_frame.f_globals["__file__"]
        module_name_tuple: Tuple[str, str] = os.path.splitext(
            os.path.basename(file_path)
        )
        module_name = module_name_tuple[0]  # Get just the name without extension

    # Set logging context if requested and not already set
    if set_context and current_logging_context.get() is None:
        current_logging_context.set(module_name)

    # Add module-specific file handler if not already added
    if module_name not in _module_handlers:

        def log_filter(record: Any) -> bool:
            return _should_log_to_module(record, module_name)

        handler_id: int = logger.add(
            f"{LOG_DIR}/{module_name}.log",
            format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {message} | module={extra[module_name]} function={function} line={line}",
            rotation="50 GB",  # Changed from "10 MB"
            retention="10 years",  # Changed from "1 week"
            enqueue=True,
            filter=log_filter,
        )
        _module_handlers[module_name] = handler_id

    # Return logger bound with module context
    return logger.bind(module=module_name)


def _should_log_to_module(record: Any, target_module: str) -> bool:
    """
    Determine if a log record should go to a specific module's log file.
    Logs go to a module file if:
    1. The record comes directly from that module, OR
    2. The logging context is set to that module (meaning this module initiated the call chain)
    """
    current_module: str = record["extra"].get("module_name", "").replace(".py", "")
    logging_context: Optional[str] = record["extra"].get("logging_context")

    # Log if this is the direct module or if this module is the logging context
    return current_module == target_module or logging_context == target_module


def with_logging_context(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Decorator that ensures a function runs within the current logging context.
    Useful for utility functions that should inherit the caller's logging context.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # Preserve the current context during function execution
        context: Optional[str] = current_logging_context.get()
        if context is None:
            # If no context is set, try to determine it from the calling frame
            frame = inspect.currentframe()
            if frame is not None and frame.f_back is not None:
                caller_frame = frame.f_back
                file_path: str = caller_frame.f_globals["__file__"]
                caller_module_tuple: Tuple[str, str] = os.path.splitext(
                    os.path.basename(file_path)
                )
                caller_module: str = caller_module_tuple[0]
                current_logging_context.set(caller_module)

        try:
            return func(*args, **kwargs)
        finally:
            # Context is automatically restored due to context variable behavior
            pass

    return wrapper


# Export the configured logger and factory function
configured_logger = logger

# progress_utils.py
"""
Reusable Rich progress-bar factory.

Usage
-----
from progress_utils import new_progress_bar

pb, task = new_progress_bar("Fetching inventory", total=len(items))
...
pb.update(task, advance=1)
"""




# single Console reused by every bar in this module
_console = Console()


def new_progress_bar(*args, **kwargs) -> Tuple[Progress, int]:
    """
    Create a Rich *full-stats* progress bar with flexible argument handling.

    Parameters
    ----------
    Accepts arguments in various forms:
    - Positional: description (str), total (int/float or list), or total first then description.
    - Keyword: description/desc, total, spinner, text_colour, console.
    - If total is a list, its length is used as total.
    - Description defaults to "Progress" if not provided.

    Returns
    -------
    progress : rich.progress.Progress
    task_id  : int
    """
    # Parse positional args
    description = None
    total = None
    if len(args) >= 1:
        if isinstance(args[0], str):
            description = args[0]
        elif isinstance(args[0], (int, float)) or isinstance(args[0], Sized):
            if isinstance(args[0], Sized):
                total = len(args[0])
            else:
                total = args[0]
    if len(args) >= 2:
        if isinstance(args[1], str) and description is None:
            description = args[1]
        elif (
            isinstance(args[1], (int, float)) or isinstance(args[1], Sized)
        ) and total is None:
            if isinstance(args[1], Sized):
                total = len(args[1])
            else:
                total = args[1]

    # Parse keyword args
    description = (
        kwargs.get("description", kwargs.get("desc", description)) or "Progress"
    )
    total = kwargs.get("total", total)
    if isinstance(total, (list, tuple)):
        total = len(total)
    spinner = kwargs.get("spinner", "dots")
    text_colour = kwargs.get("text_colour", "cyan")
    console = kwargs.get("console", None) or _console

    progress = Progress(
        SpinnerColumn(spinner),
        TextColumn(f"[bold {text_colour}]{description}"),
        TaskProgressColumn(),  # percentage
        BarColumn(bar_width=None),  # default bar
        MofNCompleteColumn(),  # X / Y
        TimeElapsedColumn(),
        TimeRemainingColumn(),
        console=console,
        expand=True,
    )

    progress.start()
    task_id = progress.add_task(description, total=total)
    return progress, task_id
