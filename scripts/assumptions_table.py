"""Write ASSUMPTIONS.md from assumptions.json, so the two never disagree.

Usage: python3 -I scripts/assumptions_table.py
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
data = json.loads((root / "assumptions.json").read_text())


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


lines = [
    "# Assumptions",
    "",
    "Every assumed value of the simulation on recorded sessions. This file is generated from",
    "`assumptions.json` by `scripts/assumptions_table.py`; edit the JSON, not this file.",
    "",
    "- **Value** is used in the main runs. **Range** is tested in the sensitivity analysis.",
    "- **Source** quotes the figure the source reports. \"Assumed\" means we found no published",
    "  source; such values have wide ranges and results should be read over the whole range.",
    "- The meaning of each assumption in the code is in the xtrackr repository, `docs/replay.md`.",
    "",
    "| Assumption | Value | Range | Description | Source | Checked |",
    "|---|---|---|---|---|---|",
]
sourced = 0
for key, a in data["assumptions"].items():
    low, high = a["range"]
    src = cell(a["source"])
    if a.get("source_url"):
        urls = " ".join(f"<{u.strip()}>" for u in a["source_url"].split(";"))
        src += " " + urls
    if not a["source"].startswith("Assumed"):
        sourced += 1
    lines.append(
        f"| `{key}` | {a['value']} | {low} to {high} | {cell(a['description'])} | {src} | {a.get('checked_on', '')} |"
    )
total = len(data["assumptions"])
lines += [
    "",
    f"{sourced} of {total} values have a published source for the value itself (some only for a bound).",
    f"{total - sourced} are assumed and tested over their range.",
    "",
    "## Safari and cookies set by the server",
    "",
    "WebKit (the engine of Safari and of every browser on iOS) limits cookies in two separate ways:",
    "",
    "1. Cookies created by JavaScript, and all other storage a script writes, are deleted after 7 days",
    "   without a visit. This is `safari_script_storage_days`. It does not depend on the server.",
    "2. Cookies set by the server in the HTTP response are limited to 7 days only when WebKit sees the",
    "   request as a third party in disguise: the host is a CNAME to a third-party domain, or the host has",
    "   no CNAME and its IP address shares fewer than the first 16 bits (IPv4) or 64 bits (IPv6) with the",
    "   IP address that served the page (an IPv4 address and an IPv6 address count as different).",
    "   Otherwise the cookie keeps its full lifetime. This is",
    "   `safari_server_cookie_days`: 400 when the tracking endpoint runs on the shop's own server or",
    "   network, 7 when it runs on another provider's network.",
    "",
    "Sources: WebKit, Tracking Prevention in WebKit, <https://webkit.org/tracking-prevention/>;",
    "WebKit commit 255849@main (21 October 2022), <https://github.com/WebKit/WebKit/commit/b0305b173106>.",
    "The WebKit sources do not name the first Safari release with the IP rule. Secondary sources say",
    "Safari 16.4 (March 2023).",
    "",
]
(root / "ASSUMPTIONS.md").write_text("\n".join(lines))
print("wrote ASSUMPTIONS.md", total, "assumptions,", sourced, "sourced")
