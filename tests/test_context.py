"""Unit tests for the conversational follow-up resolver (core/context.py)."""
import context
from context import ConversationContext


def test_more_repeats_repeatable_action():
    c = ConversationContext()
    c.update("increase volume", action="volume")
    assert c.resolve("more") == "increase volume"
    assert c.resolve("again") == "increase volume"


def test_less_inverts_direction():
    c = ConversationContext()
    c.update("increase volume", action="volume")
    assert c.resolve("less") == "decrease volume"

    c.update("decrease brightness", action="brightness")
    assert c.resolve("the other way") == "increase brightness"


def test_pronoun_verb_uses_last_entity():
    c = ConversationContext()
    c.update("open chrome", action="app", entity="chrome")
    assert c.resolve("close it") == "close chrome"


def test_non_repeatable_action_not_repeated():
    c = ConversationContext()
    c.update("what time is it", action="time")
    assert c.resolve("more") is None


def test_clear_phrases_detected():
    c = ConversationContext()
    assert c.is_clear_phrase("never mind")
    assert c.is_clear_phrase("stop")
    assert not c.is_clear_phrase("increase volume")


def test_unrelated_followup_returns_none():
    c = ConversationContext()
    c.update("increase volume", action="volume")
    assert c.resolve("open notepad") is None
