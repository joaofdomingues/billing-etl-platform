import sys
from typing import Any

from loguru import logger

from billing_etl.infrastructure.config.settings import Settings


def configure_logging(settings: Settings) -> None:
    logger.remove()
    log_format = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | {name}:{function}:{line} | {message}"
    )
    if settings.log_json:
        logger.add(
            sys.stdout,
            level=settings.log_level,
            serialize=True,
            backtrace=settings.app_debug,
            diagnose=settings.app_debug,
        )
    else:
        logger.add(
            sys.stdout,
            level=settings.log_level,
            format=log_format,
            backtrace=settings.app_debug,
            diagnose=settings.app_debug,
        )

    logger.configure(extra={"app": settings.app_name, "env": settings.app_env})


def bind_context(**kwargs: Any) -> Any:
    return logger.bind(**kwargs)
