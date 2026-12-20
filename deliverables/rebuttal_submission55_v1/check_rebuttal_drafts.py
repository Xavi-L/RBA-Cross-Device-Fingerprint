"""Validate OpenReview rebuttal drafts for length (raw & table-padded), anonymity, links, and disclosures."""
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
HARD_MAX_PADDED_CRLF = 4900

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


def pad_tables(text: str) -> str:
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].startswith("|"):
                tbl.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            widths = [max(len(r[c]) for r in tbl) for c in range(len(tbl[0]))]
            for r_idx, r in enumerate(tbl):
                if r_idx == 1:
                    out.append("| " + " | ".join("-" * max(3, w) for w in widths) + " |")
                else:
                    out.append("| " + " | ".join(r[c].ljust(widths[c]) for c in range(len(widths))) + " |")
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out)


def main() -> int:
    ok = True
    print(f"{'File':<18} {'RawLF':>6} {'PadLF':>6} {'PadCR':>6} {'Words':>5}  Status")
    print("-" * 68)
    for fname in FILES:
        p = REBUTTAL_DIR / fname
        text = p.read_text(encoding="utf-8")
        padded = pad_tables(text)
        lf = len(text)
        pad_lf = len(padded)
        pad_cr = len(padded.replace("\r\n", "\n").replace("\n", "\r\n"))
        words = len(text.split())
        errs = []
        if lf > TARGET_MAX_LF:
            errs.append(f"RawLF>{TARGET_MAX_LF}")
        if pad_cr > HARD_MAX_PADDED_CRLF:
            errs.append(f"PadCRLF>{HARD_MAX_PADDED_CRLF}")
        for pat in FORBIDDEN:
            if re.search(pat, text, flags=re.IGNORECASE):
                errs.append(f"FORBIDDEN:{pat}")
        for req in REQUIRED_PER_FILE.get(fname, ()):
            if req not in text:
                errs.append(f"MISSING:{req}")
        status = "OK" if not errs else "FAIL: " + ", ".join(errs)
        if errs:
            ok = False
        print(f"{fname:<18} {lf:>6} {pad_lf:>6} {pad_cr:>6} {words:>5}  {status}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
