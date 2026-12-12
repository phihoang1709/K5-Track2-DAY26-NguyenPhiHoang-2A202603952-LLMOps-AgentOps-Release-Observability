"""Test B1 của riêng tôi cho StickyRouter (bonus canary).

Yêu cầu của CHECKPOINTS B1: test phải FAIL nếu `assign` bốc thăm lại ở mỗi lượt
(không giữ cohort theo session), và phải kiểm soát drain khi abort.
"""

import pytest

from lab.canary import StickyRouter


def test_assign_sticky_when_percent_changes_mid_session():
    """Session đã gán không đổi cohort khi tăng tỉ lệ canary giữa chừng."""
    r = StickyRouter(salt="test")
    r.set_percent(100)  # mọi session mới vào canary
    sid = "sess-123"
    first = r.assign(sid)
    assert first == "canary"
    r.set_percent(0)  # sales giảm tỉ lệ về 0
    for _ in range(3):  # các lượt sau của CÙNG session phải giữ cohort cũ
        assert r.assign(sid) == "canary"


def test_assign_stable_session_never_flips_to_canary_on_ramp_up():
    """Session stable không bị đổi sang canary khi tăng 5% -> 25% -> 50%."""
    r = StickyRouter(salt="test")
    r.set_percent(0)
    sid = "sess-stable"
    assert r.assign(sid) == "stable"
    for pct in (5, 25, 50, 100):
        r.set_percent(pct)
        assert r.assign(sid) == "stable", f"session mở ticket bị đổi bundle khi percent={pct}"


def test_abort_drains_canary_and_new_sessions_go_stable():
    """Abort: trả danh sách session canary (sorted), session mới về stable,
    session canary đang mở vẫn giữ cohort để drain có kiểm soát."""
    r = StickyRouter(salt="test")
    r.set_percent(100)
    a, b, c = r.assign("sess-b"), r.assign("sess-a"), r.assign("sess-c")
    assert (a, b, c) == ("canary",) * 3
    drained = r.abort()
    assert drained == ["sess-a", "sess-b", "sess-c"]  # sắp xếp tăng dần
    assert r.canary_percent == 0 and r.aborted
    assert r.assign("sess-new") == "stable"          # session mới về stable
    assert r.assign("sess-a") == "canary"            # session cũ vẫn giữ để drain
    r.end_session("sess-a")
    assert r.assign("sess-a") == "stable"            # đóng xong mới về stable
