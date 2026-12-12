"""Test riêng cho B1: canary giữ nguyên bundle theo session."""

from lab.canary import StickyRouter


def _sessions(n=500):
    return [f"ticket-{i}" for i in range(n)]


def test_ramp_up_never_moves_open_sessions():
    """Tăng 5% -> 25% -> 50%: session đã mở giữ nguyên cohort ở mọi lượt sau."""
    r = StickyRouter()
    r.set_percent(5)
    first = {s: r.assign(s) for s in _sessions()}
    for pct in (25, 50):
        r.set_percent(pct)
        for s, cohort in first.items():
            assert r.assign(s) == cohort, f"{s} đổi bundle giữa chừng khi tăng lên {pct}%"


def test_reassessing_each_turn_would_have_moved_sessions():
    """Đảm bảo test trên có ý nghĩa: với cùng bộ session, bốc thăm lại theo tỉ lệ mới sẽ đổi cohort
    của một số session. Nếu assign bốc thăm lại mỗi lượt, test trên sẽ fail."""
    r = StickyRouter()
    moved = [s for s in _sessions() if r.bucket(s) >= 5 and r.bucket(s) < 50]
    assert moved, "cần có session nằm giữa 5% và 50% để test ramp-up có tác dụng"
    r.set_percent(5)
    for s in moved:
        assert r.assign(s) == "stable"
    r.set_percent(50)
    for s in moved:
        assert r.assign(s) == "stable"  # vẫn stable vì đã gán từ lúc 5%


def test_new_sessions_follow_current_percent():
    r = StickyRouter()
    r.set_percent(50)
    for s in _sessions(200):
        assert r.assign(s) == ("canary" if r.bucket(s) < 50 else "stable")


def test_abort_drains_canary_and_new_sessions_go_stable():
    r = StickyRouter()
    r.set_percent(50)
    cohorts = {s: r.assign(s) for s in _sessions(100)}
    canary = sorted(s for s, c in cohorts.items() if c == "canary")
    r.end_session(canary[0])  # ticket đã đóng không còn trong danh sách drain

    drained = r.abort()
    assert drained == sorted(canary[1:])
    assert r.canary_percent == 0 and r.aborted
    # session đang mở vẫn giữ cohort cũ để drain có kiểm soát
    assert all(r.assign(s) == "canary" for s in canary[1:])
    # mọi session mới đi stable, kể cả session có bucket thấp
    low = next(f"new-{i}" for i in range(10_000) if r.bucket(f"new-{i}") < 5)
    assert r.assign(low) == "stable"
    # set_percent sau abort cũng không đưa session mới vào canary
    r.set_percent(50)
    assert r.assign(next(f"new2-{i}" for i in range(10_000) if r.bucket(f"new2-{i}") < 5)) == "stable"
