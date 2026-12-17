"""Validate OpenReview rebuttal drafts for length, anonymity, links, and disclosures."""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
REBUTTAL_DIR = ROOT / "paper/rebuttal"

FILES = (
    "draft_general.md",
    "draft_PVsN.md",
    "draft_aKoh.md",
    "draft_hbDB.md",
    "draft_GTbD.md",
)

TARGET_MAX_LF = 4600
HARD_MAX_CRLF = 4900

FORBIDDEN = (
    r"https?://",
    r"github\.com",
    r"openreview\.net",
    r"/Users/",
    r"\bxavier\b",
    r"Xavi-L",
    r"resource54",
    r"app_resource_constrained_extension",
    r"\b47\s+manufacturers\b",
    r"\b30\s+manufacturers\b",
)

REQUIRED_PER_FILE = {
    "draft_general.md": ["0/22,626", "891/891", "semi-synthetic", "Frida"],
    "draft_PVsN.md": ["Frida", "CAP8__WEBGL50", "81/81", "36/36", "166/177", "252/0/0/0", "FAILED=11", "physical devices"],
    "draft_aKoh.md": ["BrowserFM", "FP-Inconsistent", "105/126", "166/177", "16/18", "6/6"],
    "draft_hbDB.md": ["891/891", "CAP8__WEBGL50", "semi-synthetic", "566/630", "2,018", "73/891", "physical devices"],
    "draft_GTbD.md": ["554/579", "36/126", "18/18", "0.33–0.48s", "CAP8__WEBGL50", "semi-synthetic", "physical devices"],
}


def main() -> int:
    ok = True
    print(f"{'File':<20} {'LF':>6} {'CRLF':>6} {'UTF16':>6} {'Words':>6}  Status")
    print("-" * 68)
    for fname in FILES:
        p = REBUTTAL_DIR / fname
        text = p.read_text(encoding="utf-8")
        lf = len(text)
        crlf = len(text.replace("\r\n", "\n").replace("\n", "\r\n"))
        utf16 = len(text.encode("utf-16-le")) // 2
        words = len(text.split())
        errs = []
        if lf > TARGET_MAX_LF:
            errs.append(f"LF>{TARGET_MAX_LF}")
        if crlf > HARD_MAX_CRLF:
            errs.append(f"CRLF>{HARD_MAX_CRLF}")
        for pat in FORBIDDEN:
            if re.search(pat, text, flags=re.IGNORECASE):
                errs.append(f"FORBIDDEN:{pat}")
        for req in REQUIRED_PER_FILE.get(fname, ()):
            if req not in text:
                errs.append(f"MISSING:{req}")
        status = "OK" if not errs else "FAIL: " + ", ".join(errs)
        if errs:
            ok = False
        print(f"{fname:<20} {lf:>6} {crlf:>6} {utf16:>6} {words:>6}  {status}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
