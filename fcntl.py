"""Minimal Windows compatibility shim for the Unix fcntl module.

Airflow imports ``fcntl`` during startup. On Windows, the standard library does
not expose this module, so we provide a small, no-op implementation that keeps
Airflow's CLI and DAG loading path functional in development environments.
"""

from __future__ import annotations

LOCK_EX = 1
LOCK_SH = 2
LOCK_UN = 3


def flock(fd, operation):
    """Best-effort file locking stub.

    The project runs locally for development and testing, so a no-op
    implementation is sufficient here.
    """
    return None


def lockf(fd, operation, length=0, start=0, whence=0):
    """Best-effort lockf compatibility stub."""
    return None


def fcntl(fd, op, arg=0):
    """Compatibility stub for fcntl calls."""
    return None


def ioctl(fd, op, arg=0, mutable_buffer=False):
    """Compatibility stub for ioctl calls."""
    return None


__all__ = ["LOCK_EX", "LOCK_SH", "LOCK_UN", "flock", "lockf", "fcntl", "ioctl"]
