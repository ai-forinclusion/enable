"""A11y Agent: persona task testing, safe fixes, independent verification."""
import os
import shutil
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]                      # the agent's own repo: axe-core, Babel plugin, reports
ROOT = Path(os.environ.get("A11Y_REPO") or HOME).resolve()      # the repo being checked and fixed (--repo), default: this one
REPORTS = HOME / "reports"
DATA_SRC_PLUGIN = HOME / "babel-plugin-data-src" / "index.js"
WINDOWS = os.name == "nt"

# Output has Arabic, French and arrows: a Windows console (cp1252) would crash on print.
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure") and (_s.encoding or "").lower() not in ("utf-8", "utf8"):
        _s.reconfigure(encoding="utf-8", errors="replace")


SECRET_VARS = ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY", "GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")


def app_env(**extra: str) -> dict[str, str]:
    """Environment for the app's own code (npm build, vite preview): the PR controls that code, so it gets no secrets."""
    env = {k: v for k, v in os.environ.items() if k not in SECRET_VARS}
    env["A11Y_DATA_SRC_PLUGIN"] = DATA_SRC_PLUGIN.as_uri()   # lets another repo's vite.config import the plugin
    env.update(extra)
    return env


def tool(name: str) -> str:
    """Resolve npm/npx/vite to an executable path (npm.cmd on Windows, which subprocess cannot find by bare name)."""
    return shutil.which(name) or name
