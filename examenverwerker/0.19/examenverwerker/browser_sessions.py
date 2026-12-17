"""Track local browser tabs and decide when the desktop server can stop."""
from __future__ import annotations

import threading
import time


class BrowserSessionRegistry:
    """Thread-safe registry for browser document instances using the app."""

    def __init__(
        self,
        *,
        heartbeat_timeout: float | None = None,
        shutdown_grace: float = 15.0,
        tombstone_lifetime: float = 300.0,
    ) -> None:
        if (heartbeat_timeout is not None and heartbeat_timeout <= 0) or shutdown_grace < 0 or tombstone_lifetime <= 0:
            raise ValueError("Browser session timeouts must be positive.")
        self.heartbeat_timeout = None if heartbeat_timeout is None else float(heartbeat_timeout)
        self.shutdown_grace = float(shutdown_grace)
        self.tombstone_lifetime = float(tombstone_lifetime)
        self._active: dict[str, float] = {}
        self._closed: dict[str, float] = {}
        self._ever_connected = False
        self._last_client_left_at: float | None = None
        self._lock = threading.Lock()

    @staticmethod
    def _time(now: float | None) -> float:
        return time.monotonic() if now is None else float(now)

    def _prune_closed(self, now: float) -> None:
        expired = [
            client_id for client_id, closed_at in self._closed.items()
            if now - closed_at >= self.tombstone_lifetime
        ]
        for client_id in expired:
            self._closed.pop(client_id, None)

    def _prune_active(self, now: float) -> None:
        # Heartbeat age is not proof that a browser tab has closed. Browsers
        # throttle background tabs and may suspend timers while the user is
        # working elsewhere. Keep sessions until an explicit disconnect/pagehide.
        if self.heartbeat_timeout is None:
            return
        expired = [
            client_id for client_id, last_seen in self._active.items()
            if now - last_seen >= self.heartbeat_timeout
        ]
        for client_id in expired:
            self._active.pop(client_id, None)
        if expired and not self._active and self._last_client_left_at is None:
            self._last_client_left_at = now

    def connect(self, client_id: str, *, now: float | None = None) -> bool:
        moment = self._time(now)
        with self._lock:
            self._prune_closed(moment)
            if client_id in self._closed:
                return False
            self._active[client_id] = moment
            self._ever_connected = True
            self._last_client_left_at = None
            return True

    def heartbeat(self, client_id: str, *, now: float | None = None) -> bool:
        moment = self._time(now)
        with self._lock:
            self._prune_closed(moment)
            if client_id in self._closed:
                return False
            self._active[client_id] = moment
            self._ever_connected = True
            self._last_client_left_at = None
            return True

    def disconnect(self, client_id: str, *, now: float | None = None) -> bool:
        moment = self._time(now)
        with self._lock:
            self._prune_closed(moment)
            was_active = client_id in self._active
            self._active.pop(client_id, None)
            self._closed[client_id] = moment
            if was_active and not self._active and self._ever_connected:
                self._last_client_left_at = moment
            return was_active

    @property
    def active_count(self) -> int:
        with self._lock:
            self._prune_active(time.monotonic())
            return len(self._active)

    def should_shutdown(self, *, now: float | None = None) -> bool:
        moment = self._time(now)
        with self._lock:
            self._prune_closed(moment)
            self._prune_active(moment)
            if not self._ever_connected or self._active:
                return False
            if self._last_client_left_at is None:
                self._last_client_left_at = moment
            return moment - self._last_client_left_at >= self.shutdown_grace


browser_sessions = BrowserSessionRegistry()
