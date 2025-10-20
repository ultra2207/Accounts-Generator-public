"""
Shared state manager for Streamlit generators.
Handles synchronization between iCloud and Steam generators across pages.
"""

import streamlit as st
from enum import Enum
from typing import Optional


class GeneratorType(Enum):
    """Enum for generator types."""
    ICLOUD = "icloud"
    STEAM = "steam"


class GeneratorStatus(Enum):
    """Enum for generator status."""
    STOPPED = "stopped"
    RUNNING = "running"
    ERROR = "error"


# Shared session state keys
SHARED_STATE_KEY = "_shared_generators_state"


def _get_shared_state() -> dict:
    """Get the shared generators state dictionary."""
    if SHARED_STATE_KEY not in st.session_state:
        st.session_state[SHARED_STATE_KEY] = {
            GeneratorType.ICLOUD.value: {
                "status": GeneratorStatus.STOPPED.value,
                "start_time": None,
                "data": {}
            },
            GeneratorType.STEAM.value: {
                "status": GeneratorStatus.STOPPED.value,
                "start_time": None,
                "data": {}
            }
        }
    return st.session_state[SHARED_STATE_KEY]


def get_generator_status(generator_type: GeneratorType) -> GeneratorStatus:
    """Get the current status of a generator."""
    shared_state = _get_shared_state()
    status_str = shared_state[generator_type.value]["status"]
    return GeneratorStatus(status_str)


def set_generator_status(generator_type: GeneratorType, status: GeneratorStatus) -> None:
    """Set the status of a generator."""
    shared_state = _get_shared_state()
    shared_state[generator_type.value]["status"] = status.value


def get_generator_start_time(generator_type: GeneratorType) -> Optional[float]:
    """Get the start time of a generator."""
    shared_state = _get_shared_state()
    return shared_state[generator_type.value]["start_time"]


def set_generator_start_time(generator_type: GeneratorType, start_time: Optional[float]) -> None:
    """Set the start time of a generator."""
    shared_state = _get_shared_state()
    shared_state[generator_type.value]["start_time"] = start_time


def get_generator_data(generator_type: GeneratorType, key: str, default=None):
    """Get data associated with a generator."""
    shared_state = _get_shared_state()
    return shared_state[generator_type.value]["data"].get(key, default)


def set_generator_data(generator_type: GeneratorType, key: str, value) -> None:
    """Set data associated with a generator."""
    shared_state = _get_shared_state()
    shared_state[generator_type.value]["data"][key] = value


def is_any_generator_running() -> bool:
    """Check if any generator is currently running."""
    for gen_type in GeneratorType:
        if get_generator_status(gen_type) == GeneratorStatus.RUNNING:
            return True
    return False


def get_all_generator_statuses() -> dict:
    """Get status of all generators."""
    return {
        GeneratorType.ICLOUD.value: get_generator_status(GeneratorType.ICLOUD).value,
        GeneratorType.STEAM.value: get_generator_status(GeneratorType.STEAM).value,
    }
