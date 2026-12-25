import copy

import pytest

from fdai_gateway.config import parse_policy


def test_sample_policy_loads(raw_policy):
    p = parse_policy(raw_policy)
    assert set(p.applications) == {"app-full", "app-chat", "app-tiny"}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.pop("models"),
        lambda r: r.update(max_attempts=0),
        lambda r: r.pop("backend_timeout_seconds"),
        lambda r: r.update(backend_timeout_seconds=0),
        lambda r: r.update(backend_timeout_seconds=61),
        lambda r: r.update(backend_timeout_seconds="2"),
        lambda r: r.update(extra=1),
        lambda r: r["models"]["chat-small"].update(backends=[]),
        lambda r: r["models"]["chat-small"].update(capability="images"),
        lambda r: r["applications"]["app-full"].update(token_quota=-1),
    ],
)
def test_invalid_policy_is_rejected(raw_policy, mutate):
    bad = copy.deepcopy(raw_policy)
    mutate(bad)
    with pytest.raises(ValueError):
        parse_policy(bad)


def test_duplicate_tokens_are_rejected(raw_policy):
    raw_policy["applications"]["app-chat"]["token"] = "fake-token-full"
    with pytest.raises(ValueError, match="duplicate"):
        parse_policy(raw_policy)


def test_error_text_never_contains_configured_values(raw_policy):
    raw_policy["applications"]["app-full"]["token"] = {"v": "SECRET-TOKEN-VALUE"}
    raw_policy["max_attempts"] = "SECRET-ATTEMPTS-VALUE"
    raw_policy["models"]["chat-small"]["capability"] = "SECRET-CAP-VALUE"
    with pytest.raises(ValueError) as err:
        parse_policy(raw_policy)
    text = str(err.value)
    assert "SECRET" not in text
    assert "applications/app-full/token: failed 'type'" in text
