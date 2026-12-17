"""In-memory session state for ThoughtBridge.

Sessions live only in memory for the lifetime of the process. Nothing is
written to disk. Each session is independent and isolated.
"""

from __future__ import annotations

import threading
import uuid
from typing import Dict, Optional

from .models import SessionState, Mode, Stage


class SessionManager:
    """Thread-safe in-memory session store."""

    def __init__(self) -> None:
        self._sessions: Dict[str, SessionState] = {}
        self._lock = threading.Lock()

    def create(self, mode: str = Mode.QUICK) -> SessionState:
        sid = uuid.uuid4().hex
        state = SessionState(session_id=sid, mode=mode)
        with self._lock:
            self._sessions[sid] = state
        return state

    def get(self, session_id: str) -> Optional[SessionState]:
        with self._lock:
            return self._sessions.get(session_id)

    def update(self, session_id: str, state: SessionState) -> None:
        with self._lock:
            self._sessions[session_id] = state

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def all_ids(self) -> list:
        with self._lock:
            return list(self._sessions.keys())

    def reset_all(self) -> None:
        with self._lock:
            self._sessions.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._sessions)


# Default shared manager used by the Gradio app.
SESSION_MANAGER = SessionManager()
