"""Tests for in-memory session state management."""

from thoughtbridge.session import SessionManager
from thoughtbridge.models import Mode, Stage


def test_create_and_get():
    mgr = SessionManager()
    st = mgr.create(mode=Mode.QUICK)
    assert st.session_id
    assert mgr.get(st.session_id) is st
    assert len(mgr) == 1


def test_sessions_are_isolated():
    mgr = SessionManager()
    a = mgr.create(mode=Mode.QUICK)
    b = mgr.create(mode=Mode.DEEP)
    a.thought_text = "alpha"
    b.thought_text = "beta"
    assert mgr.get(a.session_id).thought_text == "alpha"
    assert mgr.get(b.session_id).thought_text == "beta"


def test_update_replaces_state():
    mgr = SessionManager()
    st = mgr.create()
    st.stage = Stage.GENERATE
    mgr.update(st.session_id, st)
    assert mgr.get(st.session_id).stage == Stage.GENERATE


def test_delete_removes_session():
    mgr = SessionManager()
    st = mgr.create()
    mgr.delete(st.session_id)
    assert mgr.get(st.session_id) is None
    assert len(mgr) == 0


def test_missing_session_returns_none():
    mgr = SessionManager()
    assert mgr.get("does-not-exist") is None


def test_reset_all_clears():
    mgr = SessionManager()
    mgr.create()
    mgr.create()
    mgr.reset_all()
    assert len(mgr) == 0
