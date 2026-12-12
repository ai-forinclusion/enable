"""Offline license keys: only our signature unlocks paid features, and every fallback says why."""
import datetime as dt

import pytest

from a11y_agent import license as lic

D = dt.date(2026, 12, 12)


@pytest.fixture
def keys(monkeypatch):
    priv, pub = lic.keygen()
    monkeypatch.setenv("A11Y_LICENSE_PUBKEY", pub)
    return priv


def test_valid_team_key_unlocks_fixes(keys):
    k = lic.issue(keys, "acme", "team", ["acme/*"], 30, today=D)
    e = lic.check(k, "acme/shop", today=D)
    assert e.plan == "team" and e.allows("fix") and e.allows("statement") and e.reason is None


def test_no_key_is_free_without_reason(keys):
    e = lic.check(None, "acme/shop")
    assert e.plan == "free" and not e.allows("fix") and e.reason is None


def test_other_repo_falls_back_to_free(keys):
    k = lic.issue(keys, "acme", "team", ["acme/*"], 30, today=D)
    e = lic.check(k, "evil/shop", today=D)
    assert e.plan == "free" and "evil/shop" in e.reason


def test_expired_key_falls_back_to_free(keys):
    k = lic.issue(keys, "acme", "team", ["acme/*"], 30, today=D)
    e = lic.check(k, "acme/shop", today=D + dt.timedelta(days=31))
    assert e.plan == "free" and "expirée" in e.reason


def test_tampered_payload_is_rejected(keys):
    k = lic.issue(keys, "acme", "team", ["acme/*"], 30, today=D)
    prefix, body, sig = k.split(".")
    forged = lic._b64e(lic._b64d(body).replace(b'"team"', b'"enterprise"'))
    e = lic.check(f"{prefix}.{forged}.{sig}", "acme/shop", today=D)
    assert e.plan == "free" and "signature" in e.reason


def test_key_signed_by_someone_else_is_rejected(keys):
    other_priv, _ = lic.keygen()
    k = lic.issue(other_priv, "acme", "enterprise", ["*"], 30, today=D)
    assert lic.check(k, "acme/shop", today=D).plan == "free"


def test_garbage_key(keys):
    assert "illisible" in lic.check("hello", "acme/shop").reason


def test_free_plan_limits_pages():
    assert lic.PLANS["free"]["max_pages"] == 2 and not lic.PLANS["free"]["fix"]
