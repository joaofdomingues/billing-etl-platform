import importlib
import signal

import sitecustomize  # noqa: F401


def test_fcntl_module_is_available():
    fcntl = importlib.import_module("fcntl")

    assert hasattr(fcntl, "LOCK_EX")
    assert hasattr(fcntl, "LOCK_SH")
    assert hasattr(fcntl, "LOCK_UN")

    fcntl.flock(None, fcntl.LOCK_EX)
    fcntl.flock(None, fcntl.LOCK_UN)


def test_signal_alarm_is_available():
    assert hasattr(signal, "SIGALRM")
    assert signal.signal(signal.SIGALRM, signal.SIG_DFL) is signal.SIG_DFL


def test_signal_timer_api_is_available():
    assert hasattr(signal, "setitimer")
    assert hasattr(signal, "getitimer")
    assert hasattr(signal, "ITIMER_REAL")
