"""Crash-safe startup logging for the Windows GUI launcher."""
from __future__ import annotations
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import threading
from typing import Mapping

def resolve_log_directory(environ: Mapping[str, str] | None = None, home: Path | None = None) -> Path:
    """Return a per-user log directory, with a home-directory fallback."""
    values = os.environ if environ is None else environ
    local_app_data = values.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "BeatGridAnalyzer" / "logs"
    return (home or Path.home()) / "AppData" / "Local" / "BeatGridAnalyzer" / "logs"

def configure_startup_logging() -> tuple[logging.Logger, Path]:
    """Configure bounded file logging before importing the Qt application."""
    log_dir = resolve_log_directory()
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        log_dir = Path.home() / "BeatGridAnalyzer" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "application.log"
    handler = RotatingFileHandler(log_path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for existing in list(root.handlers):
        if getattr(existing, "_beatgrid_startup_handler", False):
            root.removeHandler(existing)
            existing.close()
    handler._beatgrid_startup_handler = True
    root.addHandler(handler)
    logger = logging.getLogger("beatgrid")
    logger.setLevel(logging.INFO)

    def handle_uncaught(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            return sys.__excepthook__(exc_type, exc_value, exc_traceback)
        logger.critical("Uncaught main-thread exception", exc_info=(exc_type, exc_value, exc_traceback))
    sys.excepthook = handle_uncaught

    if hasattr(threading, "excepthook"):
        def handle_thread_exception(args):
            logger.critical("Uncaught thread exception in %s", getattr(args.thread, "name", "unknown thread"),
                            exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        threading.excepthook = handle_thread_exception

    try:
        from PySide6.QtCore import qInstallMessageHandler
        def handle_qt_message(_message_type, context, message):
            location = ""
            if context is not None and getattr(context, "file", None):
                location = f" ({context.file}:{context.line})"
            logger.warning("Qt: %s%s", message, location)
        qInstallMessageHandler(handle_qt_message)
    except Exception:
        logger.debug("Qt message handler could not be installed", exc_info=True)
    logger.info("Application startup logging initialized: %s", log_path)
    return logger, log_path

def show_startup_error(message: str, title: str = "Beat Grid Analyzer 실행 오류") -> None:
    """Show an error even when launched with pythonw.exe (no console)."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
    except Exception:
        logging.getLogger("beatgrid").exception("Could not display startup error dialog")
