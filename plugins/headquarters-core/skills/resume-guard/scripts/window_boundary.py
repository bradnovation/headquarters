#!/usr/bin/env python3
"""resume-guard / window_boundary.py

Reconstructs the CURRENT Claude Code 5-hour usage window (start, end) from
local session transcripts, and prints the one-shot cron expression to arm
for the CHECK turn, at end + 1 minute.

Read-only, python3 standard library only, no network. Reads only the
'timestamp'/'type' fields of each JSONL line (plus, for a real 429, the
'isApiErrorMessage'/'quotaLimits' fields) -- never message text. Includes
transcripts under 'subagents/' directories (direct subagent files and
nested workflow agent files, e.g. 'subagents/workflows/<runId>/agent-*
.jsonl'): a 429 cuts every request, main-chain or subagent, and a real
session-limit hit can be logged in either. Files not modified since the
lookback cutoff are skipped without being opened, to keep this fast.

MODEL: windows TILE. Once a window is known to start at anchor A, the
account's windows are [A + 5h*k, A + 5h*(k+1)) for every k, for as long as
each consecutive block has at least one local request in it. A local gap
across a boundary -- a few minutes, even 40+ minutes of complete silence
in every transcript, main-chain and subagent alike -- does NOT move the
boundary; the grid keeps ticking on schedule underneath it (confirmed:
such gaps in this account's history land exactly where a real session-
limit hit's own reported reset time says the window still advanced). The
chain only breaks at a block with truly ZERO local requests anywhere in
it for its full 5 hours; after that, the next request starts a fresh
anchor and tiling resumes from there. (An earlier version walked forward
from "the first request after the previous end" every single transition,
which is wrong whenever a block has any within-block silence at all --
that model treated ordinary local quiet near a boundary as if the
boundary itself had moved, and the error compounded forward forever
because each window's end was derived from the previous window's
possibly-already-wrong start. Excluding 'subagents/' transcripts, an
earlier defect, made this worse by hiding the closest-to-boundary local
evidence, but tiling from a verified anchor is what actually fixes it.)

GROUND-TRUTH ANCHOR: a real session-limit (429) hit writes the exact
reset instant into its own transcript line as
'quotaLimits.resetsAt' (Unix epoch seconds) whenever 'isApiErrorMessage'
is true and 'quotaLimits.rateLimitType' is 'five_hour' -- this is checked
by the flag, never by matching the "You've hit your session limit"
sentence as text, since a transcript can carry that sentence as ordinary
prose without it being a real error. That resetsAt is an exact point on
the account's 5-hour grid, straight from the API, independent of any
local activity. The most recent such hit within the lookback is used as
the tiling anchor; a weekly ('seven_day') limit hit is a different quota
and is never used here.

FALLBACK (no 429 in the lookback): the first request after a local gap of
5 hours or more is treated as a fresh window's start, and tiling proceeds
from there. This gap anchor is flagged HIGH confidence only if a later
429 in the lookback reports a resetsAt landing on the same 5h phase
(within 2 minutes); otherwise LOW, and the operator's usage screen or the
next 429's own "resets at" time should be trusted over it.
"""

import os
import json
import bisect
import argparse
import datetime

HOME = os.path.expanduser("~")
PROJECTS_DIR = os.path.join(HOME, ".claude", "projects")
LOOKBACK_DAYS = 7
WINDOW = datetime.timedelta(hours=5)
GAP_CONFIRM_TOLERANCE = datetime.timedelta(minutes=2)


def iter_jsonl_files(root, cutoff_ts):
    """Every session transcript under each project dir, including nested
    'subagents/' transcripts (direct subagent files and workflow agent
    files under 'subagents/workflows/<runId>/'). A file whose mtime
    predates the lookback cutoff cannot contain a timestamp newer than
    the cutoff, so it is skipped by stat() alone, without being opened --
    this is what keeps a full-history walk fast."""
    if not os.path.isdir(root):
        return
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            if not fn.endswith(".jsonl"):
                continue
            path = os.path.join(dirpath, fn)
            try:
                if os.stat(path).st_mtime < cutoff_ts:
                    continue
            except OSError:
                continue
            yield path


def collect_signals(root, cutoff_utc, now_utc):
    """One pass per file: assistant-message timestamps (usage/timestamp
    fields only -- never message text), and real session-limit (429)
    boundary events, identified solely by 'isApiErrorMessage' + a
    'five_hour' quotaLimits.rateLimitType, never by matching error text.
    Returns (timestamps, resets, files_read) where resets is a list of
    (event_time_utc, resets_at_utc) pairs."""
    timestamps = []
    resets = []
    files_read = 0
    for path in iter_jsonl_files(root, cutoff_utc.timestamp()):
        files_read += 1
        try:
            fh = open(path, "r", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"timestamp"' not in line:
                    continue
                is_assistant = '"type":"assistant"' in line
                is_429 = '"isApiErrorMessage":true' in line
                if not is_assistant and not is_429:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                ts = d.get("timestamp")
                if not ts:
                    continue
                try:
                    t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    continue
                if not (cutoff_utc <= t <= now_utc):
                    continue
                if is_assistant and d.get("type") == "assistant":
                    timestamps.append(t)
                if is_429 and d.get("isApiErrorMessage") is True:
                    q = d.get("quotaLimits") or {}
                    if q.get("rateLimitType") == "five_hour":
                        resets_at = q.get("resetsAt")
                        if resets_at:
                            reset_dt = datetime.datetime.fromtimestamp(
                                resets_at, tz=datetime.timezone.utc
                            )
                            resets.append((t, reset_dt))
    timestamps.sort()
    resets.sort()
    return timestamps, resets, files_read


def find_gap_anchor(timestamps):
    """Fallback anchor when no 429 is available: the first request after
    the most recent >=5h local silence is the closest thing to a verified
    fresh window start that local data alone can offer."""
    anchor = None
    for i in range(1, len(timestamps)):
        if timestamps[i] - timestamps[i - 1] >= WINDOW:
            anchor = timestamps[i]
    if anchor is None and timestamps:
        anchor = timestamps[0]
    return anchor


def select_anchor(resets, timestamps, cutoff, now):
    """Choose the grid boundary to tile from. Returns
    (anchor_boundary, kind, event_ts, confirmed):
      kind == "429": a real session-limit hit's resetsAt, ground truth.
      kind == "gap": the fallback first-request-after-a->=5h-gap anchor;
        `confirmed` is True if a later 429 in the lookback reports a
        resetsAt on the same 5h phase (within GAP_CONFIRM_TOLERANCE).
    """
    in_range = [(t, r) for t, r in resets if cutoff <= t <= now]
    if in_range:
        event_ts, boundary = max(in_range, key=lambda pair: pair[0])
        return boundary, "429", event_ts, True

    anchor = find_gap_anchor(timestamps)
    if anchor is None:
        return None, None, None, False

    confirmed = False
    for event_ts, boundary in resets:
        if anchor < event_ts <= now:
            offset = (boundary - anchor) % WINDOW
            if offset > WINDOW / 2:
                offset = WINDOW - offset
            if offset <= GAP_CONFIRM_TOLERANCE:
                confirmed = True
                break
    return anchor, "gap", None, confirmed


def block_has_activity(block_start, timestamps):
    """Whether any timestamp falls in [block_start, block_start+WINDOW).
    timestamps is sorted, so this is a binary search, not a scan."""
    lo = bisect.bisect_left(timestamps, block_start)
    hi = bisect.bisect_left(timestamps, block_start + WINDOW)
    return hi > lo


def tile_to_now(anchor_boundary, timestamps, now):
    """Walk 5h blocks forward from a verified grid boundary through
    `now`. Tiles as long as each block has at least one local request;
    a block with zero local activity breaks the tile, and the first
    request after it becomes a fresh anchor to resume tiling from."""
    if anchor_boundary > now:
        # `now` is still inside the window that ends at anchor_boundary.
        return anchor_boundary - WINDOW
    cur = anchor_boundary
    while cur + WINDOW <= now:
        if block_has_activity(cur, timestamps):
            cur += WINDOW
        else:
            later = [t for t in timestamps if t >= cur + WINDOW]
            if not later:
                break
            cur = later[0]
    return cur


def parse_as_of(value):
    """Parse an --as-of value into an aware UTC datetime. A value with no
    UTC offset is treated as local time (matching how the operator would
    read it off a wall clock), using the system's timezone rules for that
    date so historical DST is honored."""
    dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt.astimezone(datetime.timezone.utc)


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--as-of",
        dest="as_of",
        default=None,
        help=(
            "Replay as of this ISO timestamp instead of the real current "
            "time (e.g. 2026-09-17T18:01); naive values are read as local "
            "time. For testing the chain reconstruction against a known "
            "instant."
        ),
    )
    return p.parse_args()


def main():
    args = parse_args()
    if args.as_of:
        now = parse_as_of(args.as_of)
    else:
        now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(days=LOOKBACK_DAYS)

    timestamps, resets, files_read = collect_signals(PROJECTS_DIR, cutoff, now)
    if not timestamps:
        print(f"no assistant timestamps found in the last {LOOKBACK_DAYS} days "
              f"({files_read} files scanned); cannot reconstruct a window.")
        return

    anchor_boundary, anchor_kind, anchor_event_ts, confirmed = select_anchor(
        resets, timestamps, cutoff, now
    )
    if anchor_boundary is None:
        print(f"no usable anchor found in the last {LOOKBACK_DAYS} days "
              f"({files_read} files scanned); cannot reconstruct a window.")
        return

    start = tile_to_now(anchor_boundary, timestamps, now)
    end = start + WINDOW

    if now >= end:
        raw_end_str = end.astimezone().strftime("%Y-%m-%d %H:%M %Z")
        print("next request opens a new window; arm after your first turn.")
        print(f"(last reconstructed window ended {raw_end_str}, now is past it)")
        return

    local_end = end.astimezone()
    local_start = start.astimezone()
    cron_time = local_end.replace(second=0, microsecond=0) + datetime.timedelta(minutes=1)
    cron_expr = f"{cron_time.minute} {cron_time.hour} {cron_time.day} {cron_time.month} *"

    if anchor_kind == "429":
        confidence = "HIGH"
        anchor_desc = (
            f"429 at {anchor_event_ts.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')} "
            f"said resets {anchor_boundary.astimezone().strftime('%-I:%M%p %Z')}"
        )
    else:
        confidence = "HIGH" if confirmed else "LOW"
        anchor_desc = (
            f"gap anchor at {anchor_boundary.astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')} "
            f"(>=5h local silence before it)"
            + (" -- confirmed by a later 429 on the same phase" if confirmed
               else " -- not yet confirmed by a later 429; trust the operator's "
                    "usage screen or the next 429's reset time over this")
        )

    print(f"window start: {local_start.strftime('%Y-%m-%d %H:%M %Z')}")
    print(f"window end:   {local_end.strftime('%Y-%m-%d %H:%M %Z')}")
    print(f"cron (end+1min, minute hour dom month *): {cron_expr}")
    print(f"local signals: {len(timestamps)} assistant timestamps, {len(resets)} "
          f"five-hour 429 boundar{'y' if len(resets) == 1 else 'ies'} seen "
          f"(lookback {LOOKBACK_DAYS}d, {files_read} files scanned)")
    print(f"confidence: {confidence}")
    print(f"anchor: {anchor_desc}")


if __name__ == "__main__":
    main()
