from __future__ import annotations

from threading import Event, RLock

import psutil


class BurnCancelled(Exception):
    """Raised when the user explicitly stops the current burn job."""


class BurnControl:
    """Thread-safe pause/resume/stop controller for the active FFmpeg child."""

    def __init__(self):
        self._lock = RLock()
        self._resume_event = Event()
        self._resume_event.set()
        self._paused = False
        self._stop_requested = False
        self._process = None

    @property
    def paused(self) -> bool:
        with self._lock:
            return self._paused

    @property
    def stop_requested(self) -> bool:
        with self._lock:
            return self._stop_requested

    def attach(self, popen_process):
        process = psutil.Process(popen_process.pid)
        with self._lock:
            if self._stop_requested:
                process.terminate()
                return
            self._process = process
            if self._paused:
                process.suspend()

    def detach(self, popen_process):
        with self._lock:
            if self._process is not None and self._process.pid == popen_process.pid:
                self._process = None

    def pause(self):
        with self._lock:
            if self._stop_requested or self._paused:
                return
            if self._process is not None:
                self._process.suspend()
            self._paused = True
            self._resume_event.clear()

    def resume(self):
        with self._lock:
            if not self._paused:
                return
            if self._process is not None:
                self._process.resume()
            self._paused = False
            self._resume_event.set()

    def request_stop(self):
        with self._lock:
            self._stop_requested = True
            self._paused = False
            self._resume_event.set()
            process = self._process
            if process is not None:
                try:
                    process.resume()
                except psutil.NoSuchProcess:
                    pass
                try:
                    process.terminate()
                except psutil.NoSuchProcess:
                    pass

    def wait_until_resumed(self) -> bool:
        while not self._resume_event.wait(0.1):
            if self.stop_requested:
                return False
        return not self.stop_requested
