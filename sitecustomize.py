"""Site customization for Windows compatibility with Airflow.

This module is automatically imported by Python at startup when present on the
import path. It patches missing Unix-only attributes that Airflow expects.
"""

from __future__ import annotations

import signal
import sys
import types

if "pwd" not in sys.modules:
    pwd_module = types.ModuleType("pwd")
    pwd_module.getpwnam = lambda name: None
    pwd_module.getpwuid = lambda uid: None
    sys.modules["pwd"] = pwd_module

if "resource" not in sys.modules:
    resource_module = types.ModuleType("resource")
    resource_module.RLIMIT_NOFILE = 1
    resource_module.RLIM_INFINITY = 0
    resource_module.getrlimit = lambda *args, **kwargs: (0, 0)
    resource_module.setrlimit = lambda *args, **kwargs: None
    sys.modules["resource"] = resource_module

if not hasattr(signal, "SIGALRM"):
    signal.SIGALRM = 14

if not hasattr(signal, "SIGQUIT"):
    signal.SIGQUIT = 3

if not hasattr(signal, "SIGTERM"):
    signal.SIGTERM = 15

if not hasattr(signal, "SIGUSR2"):
    signal.SIGUSR2 = 12

if not hasattr(signal, "ITIMER_REAL"):
    signal.ITIMER_REAL = 0

if not hasattr(signal, "setitimer"):
    signal.setitimer = lambda *args, **kwargs: None

if not hasattr(signal, "getitimer"):
    signal.getitimer = lambda *args, **kwargs: (0, 0)

if not hasattr(signal, "SIG_DFL"):
    signal.SIG_DFL = 0

if not hasattr(signal, "SIG_IGN"):
    signal.SIG_IGN = 1

_original_signal = getattr(signal, "signal", None)


def _compat_signal(signum, handler):
    if signum == getattr(signal, "SIGALRM", None):
        return handler
    if _original_signal is None:
        return handler
    try:
        return _original_signal(signum, handler)
    except ValueError:
        return handler


signal.signal = _compat_signal
signal.alarm = lambda *args, **kwargs: None

if "fcntl" not in sys.modules:
    fcntl_module = types.ModuleType("fcntl")
    fcntl_module.LOCK_EX = 1
    fcntl_module.LOCK_SH = 2
    fcntl_module.LOCK_UN = 3
    fcntl_module.flock = lambda *args, **kwargs: None
    fcntl_module.lockf = lambda *args, **kwargs: None
    fcntl_module.fcntl = lambda *args, **kwargs: None
    fcntl_module.ioctl = lambda *args, **kwargs: None
    sys.modules["fcntl"] = fcntl_module
