"""Opt-in local observations. Never echo journal fields or connector names."""
import json
from pathlib import Path
import re
import subprocess
import time


DRM = Path("/sys/class/drm")
MINUTES = 15
LIMIT = 200
_FIELDS = {"status": ("connected", "disconnected", "unknown"),
           "enabled": ("enabled", "disabled"),
           "dpms": ("on", "standby", "suspend", "off")}
_APP = ("8bitdo-linux", "button-buddy", "pudgypad")
# Each expression runs in journalctl and again locally against its expected
# source. A refresh notice can also appear before a preview or a failed action.
_EVENTS = {
    "kernel": {
        "suspend": ("Suspend entries", ("kernel",), r"^PM: suspend entry\b"),
        "resume": ("Suspend exits", ("kernel",), r"^PM: suspend exit\b"),
        "nvidia_flip_timeout": ("NVIDIA DRM flip timeouts", ("kernel",),
                                r"nvidia[-_]drm.*flip(?: event|_done)? (?:timeout|timed out)"),
    },
    "user": {
        "refresh": ("PudgyPad display refresh notices", _APP, r"^All screens: DPMS off for "),
        "display_on": ("PudgyPad display power-on requests", _APP, r"^Requested display power on for all screens"),
        "alsa_broken_pipe": ("PipeWire ALSA broken pipes on any output", ("pipewire", "pipewire-pulse"),
                             r"spa\.alsa:.*Broken pipe"),
    },
}


def _connectors():
    try:
        ports = sorted(p for p in DRM.iterdir() if re.fullmatch(r"card[0-9]+-HDMI-[AB]-[0-9]+", p.name))
    except OSError:
        return {"status": "unavailable", "connectors": []}
    result = {"status": "ok" if ports else "none", "connectors": []}
    for port in ports:
        fields = {}
        for field, allowed in _FIELDS.items():
            try:
                value = (port / field).read_text(encoding="ascii").strip().lower()
            except (OSError, UnicodeError):
                value = ""
            if value not in allowed:
                result["status"] = "partial"
                value = "unavailable"
            fields[field] = value
        result["connectors"].append(fields)
    return result


def _journal(source, now):
    events = _EVENTS[source]
    pattern = "|".join(expr for _, _, expr in events.values())
    start = now - MINUTES * 60
    # Default JSON output caps large fields. Never use --all, request a
    # password, or forward stderr, which can contain local identifiers.
    command = ["journalctl", "--user" if source == "user" else "--dmesg", "--boot=0",
               "--no-pager", "--output=json", "--output-fields=SYSLOG_IDENTIFIER,MESSAGE",
               f"--since=@{start}", f"--until=@{now + 1}", f"--lines={LIMIT + 1}", f"--grep=(?i){pattern}"]
    unavailable = {"status": "unavailable", "events": {}}
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return unavailable
    # journalctl --grep exits 1 without output when no entry matched.
    if result.returncode and not (result.returncode == 1 and not result.stdout and not result.stderr):
        return unavailable
    if result.stderr and not result.stdout:
        return unavailable
    rows = result.stdout.splitlines()
    partial = bool(result.stderr) or len(rows) > LIMIT
    totals = {key: {"count": 0, "last": None} for key in events}
    for row in rows[:LIMIT]:
        try:
            record = json.loads(row)
            stamp = record["__REALTIME_TIMESTAMP"]
            sender, message = record["SYSLOG_IDENTIFIER"], record["MESSAGE"]
            if not (isinstance(stamp, str) and re.fullmatch(r"[0-9]{1,20}", stamp)
                    and isinstance(sender, str) and isinstance(message, str)):
                raise ValueError
        except (KeyError, TypeError, ValueError, RecursionError):
            partial = True
            continue
        second = int(stamp) // 1_000_000
        if not start <= second <= now:
            continue
        for key, (_, senders, expr) in events.items():
            if sender in senders and re.search(expr, message, re.I):
                totals[key]["count"] += 1
                totals[key]["last"] = max(totals[key]["last"] or 0, second)
    return {"status": "partial" if partial else "ok", "events": totals}


def report():
    now = int(time.time())
    drm = _connectors()
    journal = {source: _journal(source, now) for source in _EVENTS}
    lines = [time.strftime("Snapshot at %H:%M:%S local time", time.localtime(now))]
    if drm["status"] == "unavailable":
        lines.append("Linux display information is unavailable.")
    elif drm["status"] == "none":
        lines.append("Linux lists no HDMI connectors.")
    for index, port in enumerate(drm["connectors"], 1):
        lines.append(f"HDMI {index} · link {port['status']} · output {port['enabled']} · DPMS {port['dpms']}")
    lines.append(f"\nCurrent boot · last {MINUTES} minutes")
    timeline = []
    for source, data in journal.items():
        if data["status"] == "unavailable":
            lines.append(f"{source.capitalize()} journal unavailable.")
            continue
        if data["status"] == "partial":
            lines.append(f"Only part of the {source} journal could be checked.")
        for key, item in data["events"].items():
            if item["count"]:
                second = item["last"]
                item["last"] = time.strftime("%H:%M:%S", time.localtime(second))
                timeline.append((second, f"{_EVENTS[source][key][0]} · {item['count']} · last at {item['last']}"))
        if not any(item["count"] for item in data["events"].values()):
            lines.append(f"No matching {source} entries were visible.")
    lines.extend(line for _, line in sorted(timeline))
    lines.append("\nA connected display can still be blank. Check picture and sound separately. "
                 "Timing alone cannot establish the cause of a fault.")
    return {"summary": "\n".join(lines), "window_minutes": MINUTES, "drm": drm, "journal": journal}
