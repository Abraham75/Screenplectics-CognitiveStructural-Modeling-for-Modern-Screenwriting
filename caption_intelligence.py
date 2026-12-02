"""Strict basic SRT/WebVTT conversion; no silent loss of advanced markup."""
from dataclasses import dataclass
import re
from hashlib import sha256
from shared_intelligence import Contribution, Kind

@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str

def timestamp(value):
    m = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})", value)
    if not m:
        raise ValueError("Unsupported timestamp: " + value)
    h, minute, sec, ms = map(int, m.groups())
    return ((h * 60 + minute) * 60 + sec) * 1000 + ms

def parse(raw, fmt):
    if fmt not in ("srt", "vtt"):
        raise ValueError("Only basic SRT and WebVTT supported")
    raw = raw.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if fmt == "vtt":
        if not raw.startswith("WEBVTT\n\n"):
            raise ValueError("Expected plain WEBVTT header")
        raw = raw[len("WEBVTT\n\n"):]
    cues = []
    for block in re.split(r"\n[ \t]*\n", raw):
        lines = block.splitlines()
        if lines and "-->" not in lines[0]:
            if fmt == "srt" and lines[0].isdigit():
                lines = lines[1:]
            else:
                raise ValueError("Unsupported cue identifier or metadata")
        if len(lines) < 2:
            raise ValueError("Missing timing or text")
        parts = lines[0].split(" --> ")
        if len(parts) != 2:
            raise ValueError("Invalid timing line")
        start, end = map(timestamp, parts)
        body = "\n".join(lines[1:])
        if end <= start or not body.strip() or re.search(r"[<>&]", body):
            raise ValueError("Invalid interval or unsupported markup/entity")
        cues.append(Cue(start, end, body))
    return tuple(cues)

def stamp(ms, fmt):
    seconds, fraction = divmod(ms, 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    sep = "," if fmt == "srt" else "."
    return f"{hours:02}:{minute:02}:{sec:02}{sep}{fraction:03}"

def convert(raw, source, target):
    if target not in ("srt", "vtt"):
        raise ValueError("Unsupported output format")
    cues = parse(raw, source)
    blocks = []
    for i, cue in enumerate(cues, 1):
        prefix = f"{i}\n" if target == "srt" else ""
        blocks.append(prefix + f"{stamp(cue.start,target)} --> {stamp(cue.end,target)}\n" + cue.text)
    return ("WEBVTT\n\n" if target == "vtt" else "") + "\n\n".join(blocks) + "\n"

def inspect(cues, *, media_duration_ms=None, max_chars=42, max_cps=20):
    issues = []
    previous_end = 0
    for i, cue in enumerate(cues, 1):
        if cue.start < previous_end:
            issues.append((i, "overlap_or_order"))
        previous_end = max(previous_end, cue.end)
        if media_duration_ms is not None and cue.end > media_duration_ms:
            issues.append((i, "outside_media"))
        if any(len(line) > max_chars for line in cue.text.splitlines()):
            issues.append((i, "line_length"))
        if len(cue.text.replace("\n", "")) * 1000 / (cue.end - cue.start) > max_cps:
            issues.append((i, "reading_speed"))
    return tuple(issues)

def publish_review(context, actor, raw, fmt, asset_id, run_id, **policy):
    """Publish deterministic findings, not an SDH certification."""
    cues = parse(raw, fmt)
    issues = inspect(cues, **policy)
    digest = sha256(raw.encode("utf-8")).hexdigest()
    item = Contribution(run_id, actor, Kind.EVIDENCE, "caption:" + asset_id,
        f"{len(cues)} cues; technical warnings: {issues!r}; policy: {policy!r}",
        sources=(f"sha256:{digest}",),
        limitations=("Audio alignment, speaker accuracy and SDH completeness require human review.",
                     "Default reading speed and length are advisory, not channel certification."))
    context.publish(actor, item)
    return issues
