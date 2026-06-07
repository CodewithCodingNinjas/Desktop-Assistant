"""Unit tests for the destructive-action confirmation gate (core/safety.py)."""
import safety
from safety import ConfirmationGuard


def test_benign_commands_pass_through():
    g = ConfirmationGuard()
    for cmd in ("increase volume", "what time is it", "open chrome", "lock screen"):
        assert g.evaluate(cmd).kind == "pass"
    assert not g.is_pending()


def test_shutdown_requires_confirmation_then_executes():
    g = ConfirmationGuard()
    d1 = g.evaluate("please shut down the computer")
    assert d1.kind == "respond"
    assert g.is_pending() and g.pending_label() == "shutdown"

    d2 = g.evaluate("yes")
    assert d2.kind == "execute"
    assert d2.command == "shutdown" and d2.label == "shutdown"
    assert not g.is_pending()          # gate cleared after firing


def test_deny_cancels_staged_action():
    g = ConfirmationGuard()
    g.evaluate("restart")
    d = g.evaluate("no")
    assert d.kind == "respond" and "Cancelled" in d.response
    assert not g.is_pending()


def test_empty_recycle_canonical_phrase():
    g = ConfirmationGuard()
    assert g.evaluate("empty the recycle bin").kind == "respond"
    d = g.evaluate("go ahead")
    assert d.kind == "execute" and d.command == "empty recycle bin"


def test_cancel_shutdown_is_not_destructive():
    g = ConfirmationGuard()
    assert g.classify_destructive("cancel shutdown") is None
    assert g.evaluate("cancel shutdown").kind == "pass"


def test_ttl_expiry_drops_stale_confirmation():
    clock = {"t": 1000.0}
    g = ConfirmationGuard(ttl_seconds=30, clock=lambda: clock["t"])
    assert g.evaluate("shutdown").kind == "respond"
    assert g.is_pending()
    clock["t"] += 31                    # past TTL
    assert not g.is_pending()
    # A later "yes" must NOT execute the expired action.
    assert g.evaluate("yes").kind == "pass"


def test_disabled_guard_passes_destructive():
    g = ConfirmationGuard(require_confirmation=False)
    assert g.evaluate("shutdown").kind == "pass"


def test_tool_path_staging():
    g = ConfirmationGuard()
    prompt = g.stage_from_tool("shutdown")
    assert prompt and g.is_pending()
    assert g.evaluate("confirm").kind == "execute"


def test_unrelated_utterance_while_pending_drops_stage():
    g = ConfirmationGuard()
    g.evaluate("shutdown")
    # Neither yes nor no -> stage is dropped, new command routed normally.
    d = g.evaluate("what time is it")
    assert d.kind == "pass"
    assert not g.is_pending()
