"""Offline starting points for user-led wake research and hardware reports."""
from . import VERSION, system_report, wol_prompt


DOCUMENTATION_URL = "https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/wake-on-lan.md"
CONTRIBUTION_URL = (
    "https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/hardware-notes.md#system-capability-reports"
)


def guide():
    """Return a fresh manual draft; do not collect hardware or initiate a test."""
    return {
        "prompt": wol_prompt.PROMPT,
        "report": system_report.draft(VERSION),
        "documentation_url": DOCUMENTATION_URL,
        "contribution_url": CONTRIBUTION_URL,
    }
