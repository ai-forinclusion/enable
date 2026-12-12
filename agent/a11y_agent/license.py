"""License keys, checked offline: no server, no phone-home, the client's code never leaves its CI.

A key is   A11Y1.<payload>.<signature>   (base64url). The payload is JSON:
    {"org": "acme", "plan": "team", "repos": ["acme/*"], "expires": "2027-12-31", "issued": "2026-12-12"}
signed with our Ed25519 private key; the agent only embeds the PUBLIC key, so nobody can forge a key.
Where the key comes from: env A11Y_LICENSE, else the file .a11y/license. No key, a bad key, an expired key or
another repo → the free plan, and the report says why. A key is not a secret: it only works on the repos it names.

    python -m a11y_agent.license keygen                       → a new key pair (keep the private one off any repo)
    python -m a11y_agent.license issue --org acme --plan team --repos 'acme/*' --days 365
    python -m a11y_agent.license verify [KEY] [--repo owner/name]
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import fnmatch
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any

from . import ROOT

# Our public key (the private one is never in the repo). Tests override it with A11Y_LICENSE_PUBKEY.
PUBLIC_KEY = "3kUKJohSoMjDd9MwH2LnJWdMt2wDYKrpBY3RO1uSFmk"
PREFIX = "A11Y1"

PLANS: dict[str, dict[str, Any]] = {
    # free: the persona walks and the barrier report, so a team sees the problem on its own app
    "free": {"fix": False, "auditor": False, "statement": False, "max_pages": 2},
    # team: verified fix PRs, vision auditor, draft statement
    "team": {"fix": True, "auditor": True, "statement": True, "max_pages": 20},
    "enterprise": {"fix": True, "auditor": True, "statement": True, "max_pages": None},
}


@dataclass
class Entitlement:
    plan: str
    features: dict[str, Any]
    org: str | None = None
    expires: str | None = None
    repo: str | None = None
    reason: str | None = None           # why we fell back to free, if we did
    payload: dict[str, Any] = field(default_factory=dict)

    def allows(self, feature: str) -> bool:
        return bool(self.features.get(feature))

    def note_fr(self) -> str:
        if self.plan == "free":
            why = f" ({self.reason})" if self.reason else ""
            return f"Plan gratuit{why} : parcours et rapport seulement. Correctifs vérifiés, auditeur et déclaration : licence Team."
        return f"Licence {self.plan} · {self.org} · valable jusqu'au {self.expires}"


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _pubkey() -> str:
    return os.environ.get("A11Y_LICENSE_PUBKEY") or PUBLIC_KEY


def current_repo() -> str | None:
    """owner/name: GITHUB_REPOSITORY in CI, else the git remote."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return None
    if not url:
        return None
    path = url.split("github.com", 1)[-1].lstrip(":/").removesuffix(".git")
    return path or None


def free(reason: str | None, repo: str | None = None) -> Entitlement:
    return Entitlement("free", dict(PLANS["free"]), repo=repo, reason=reason)


def check(key: str | None, repo: str | None, today: dt.date | None = None) -> Entitlement:
    from nacl.exceptions import BadSignatureError
    from nacl.signing import VerifyKey

    if not key:
        return free(None, repo)
    try:
        prefix, body, sig = key.strip().split(".")
        if prefix != PREFIX:
            raise ValueError
        VerifyKey(_b64d(_pubkey())).verify(body.encode(), _b64d(sig))
        p = json.loads(_b64d(body))
    except BadSignatureError:
        return free("clé de licence invalide (signature)", repo)
    except Exception:
        return free("clé de licence illisible", repo)
    if p.get("plan") not in PLANS or p["plan"] == "free":
        return free("plan inconnu", repo)
    if (today or dt.date.today()) > dt.date.fromisoformat(p["expires"]):
        return free(f"licence expirée le {p['expires']}", repo)
    if repo and not any(fnmatch.fnmatch(repo.lower(), pat.lower()) for pat in p.get("repos", [])):
        return free(f"licence non valable pour {repo}", repo)
    return Entitlement(p["plan"], dict(PLANS[p["plan"]]), org=p.get("org"), expires=p["expires"], repo=repo, payload=p)


def load_key() -> str | None:
    if os.environ.get("A11Y_LICENSE"):
        return os.environ["A11Y_LICENSE"]
    f = ROOT / ".a11y" / "license"
    return f.read_text(encoding="utf-8").strip() if f.exists() else None


def current() -> Entitlement:
    return check(load_key(), current_repo())


# --- issuing (our side only: needs the private key) ---------------------------------

def keygen() -> tuple[str, str]:
    from nacl.signing import SigningKey
    sk = SigningKey.generate()
    return _b64e(bytes(sk)), _b64e(bytes(sk.verify_key))


def issue(private_key: str, org: str, plan: str, repos: list[str], days: int, today: dt.date | None = None) -> str:
    from nacl.signing import SigningKey
    if plan not in PLANS or plan == "free":
        raise ValueError(f"plan must be one of {[p for p in PLANS if p != 'free']}")
    t = today or dt.date.today()
    payload = {"org": org, "plan": plan, "repos": repos, "issued": t.isoformat(),
               "expires": (t + dt.timedelta(days=days)).isoformat()}
    body = _b64e(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    sig = SigningKey(_b64d(private_key)).sign(body.encode()).signature
    return f"{PREFIX}.{body}.{_b64e(sig)}"


def main() -> None:
    ap = argparse.ArgumentParser(description="A11y Agent licenses")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("keygen")
    i = sub.add_parser("issue")
    i.add_argument("--org", required=True)
    i.add_argument("--plan", required=True, choices=[p for p in PLANS if p != "free"])
    i.add_argument("--repos", nargs="+", required=True, help="owner/name patterns, e.g. 'acme/*'")
    i.add_argument("--days", type=int, default=365)
    v = sub.add_parser("verify")
    v.add_argument("key", nargs="?")
    v.add_argument("--repo")
    a = ap.parse_args()
    if a.cmd == "keygen":
        priv, pub = keygen()
        print(f"PRIVATE (keep secret, never commit): {priv}\nPUBLIC  (put in license.py):          {pub}")
    elif a.cmd == "issue":
        signing = os.environ.get("A11Y_LICENSE_PRIVATE_KEY")
        if not signing:
            sys.exit("set A11Y_LICENSE_PRIVATE_KEY")
        print(issue(signing, a.org, a.plan, a.repos, a.days))
    else:
        e = check(a.key or load_key(), a.repo or current_repo())
        print(json.dumps({"plan": e.plan, "org": e.org, "expires": e.expires, "repo": e.repo, "reason": e.reason,
                          "features": e.features}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
