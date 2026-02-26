#!/usr/bin/env python3
"""
Claude Code Daily Log Parser.

Parses the day's Claude Code conversation logs and saves a readable
summary to a local JSON file, including per-session and total time tracking.
The user can then ask Claude Code to post it to Notion via MCP.
"""

import json
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from glob import glob
from pathlib import Path

LOGS_DIR = Path.home() / ".claude" / "projects"
OUTPUT_DIR = Path(__file__).parent / "summaries"
SGT = timezone(timedelta(hours=8))


def get_todays_logs(target_date=None):
    """Find and parse all JSONL log entries from target date across all projects."""
    if target_date is None:
        target_date = datetime.now().strftime("%Y-%m-%d")

    entries = []
    for jsonl_path in glob(str(LOGS_DIR / "*" / "*.jsonl")):
        with open(jsonl_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                ts = entry.get("timestamp")
                if not ts or not ts.startswith(target_date):
                    continue

                entries.append(entry)

    entries.sort(key=lambda e: e.get("timestamp", ""))
    return entries


def parse_timestamp(ts_str):
    """Parse ISO timestamp to datetime."""
    if not ts_str:
        return None
    try:
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def format_duration(seconds):
    """Format seconds into human-readable duration."""
    if seconds < 60:
        return f"{int(seconds)}s"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    if hours > 0:
        return f"{hours}h {minutes}min"
    return f"{minutes}min"


def calculate_session_times(entries):
    """Calculate time spent per session with idle gap detection.

    Uses a 5-minute idle threshold — if there's a >5min gap between
    consecutive messages, that gap is excluded (user was away).
    """
    IDLE_THRESHOLD = 300  # 5 minutes in seconds

    sessions = {}
    for entry in entries:
        sid = entry.get("sessionId", "unknown")
        ts = parse_timestamp(entry.get("timestamp"))
        if ts is None:
            continue
        if sid not in sessions:
            sessions[sid] = []
        sessions[sid].append(ts)

    session_times = {}
    for sid, timestamps in sessions.items():
        timestamps.sort()
        if len(timestamps) < 2:
            session_times[sid] = {
                "start": timestamps[0],
                "end": timestamps[0],
                "active_seconds": 0,
                "wall_seconds": 0,
            }
            continue

        active_seconds = 0
        for i in range(1, len(timestamps)):
            gap = (timestamps[i] - timestamps[i - 1]).total_seconds()
            if gap <= IDLE_THRESHOLD:
                active_seconds += gap

        wall_seconds = (timestamps[-1] - timestamps[0]).total_seconds()
        session_times[sid] = {
            "start": timestamps[0],
            "end": timestamps[-1],
            "active_seconds": active_seconds,
            "wall_seconds": wall_seconds,
        }

    return session_times


def extract_conversation(entries):
    """Extract readable conversation text from log entries."""
    lines = []
    sessions = {}
    tool_counts = Counter()

    for entry in entries:
        entry_type = entry.get("type")
        session_id = entry.get("sessionId", "unknown")

        if session_id not in sessions:
            sessions[session_id] = {"user_msgs": [], "tools": []}
            lines.append(f"\n--- Session: {session_id[:8]} ---\n")

        if entry_type == "user":
            msg = entry.get("message", {})
            content = msg.get("content", "")
            if isinstance(content, str) and content.strip():
                clean = content.strip()[:300]
                lines.append(f"USER: {clean}")
                sessions[session_id]["user_msgs"].append(clean)
            elif isinstance(content, list):
                text_parts = []
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        text_parts.append(block.get("text", ""))
                    elif isinstance(block, str):
                        text_parts.append(block)
                combined = "\n".join(text_parts).strip()
                if combined:
                    lines.append(f"USER: {combined[:300]}")
                    sessions[session_id]["user_msgs"].append(combined[:300])

        elif entry_type == "assistant":
            msg = entry.get("message", {})
            content = msg.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            text = block.get("text", "").strip()
                            if text:
                                lines.append(f"ASSISTANT: {text[:500]}")
                        elif block.get("type") == "tool_use":
                            tool = block.get("name", "unknown")
                            lines.append(f"TOOL_USE: {tool}")
                            tool_counts[tool] += 1
                            sessions[session_id]["tools"].append(tool)

    return {
        "conversation": "\n".join(lines),
        "session_count": len(sessions),
        "sessions": sessions,
        "tool_counts": dict(tool_counts.most_common(20)),
    }


def main():
    target_date = sys.argv[1] if len(sys.argv) > 1 else None
    date_str = target_date or datetime.now().strftime("%Y-%m-%d")

    print(f"Processing logs for {date_str}...")

    entries = get_todays_logs(target_date)
    if not entries:
        print(f"No log entries found for {date_str}.")
        sys.exit(0)

    result = extract_conversation(entries)
    conversation = result["conversation"]

    if len(conversation.strip()) < 50:
        print("Not enough conversation content. Skipping.")
        sys.exit(0)

    # Calculate time tracking
    session_times = calculate_session_times(entries)
    total_active = sum(s["active_seconds"] for s in session_times.values())
    total_wall = sum(s["wall_seconds"] for s in session_times.values())

    time_breakdown = {}
    for sid, times in session_times.items():
        start_sgt = times["start"].astimezone(SGT)
        end_sgt = times["end"].astimezone(SGT)
        time_breakdown[sid[:8]] = {
            "start": start_sgt.strftime("%I:%M %p"),
            "end": end_sgt.strftime("%I:%M %p"),
            "active": format_duration(times["active_seconds"]),
            "wall": format_duration(times["wall_seconds"]),
            "active_seconds": times["active_seconds"],
        }

    OUTPUT_DIR.mkdir(exist_ok=True)
    output = {
        "date": date_str,
        "entry_count": len(entries),
        "session_count": result["session_count"],
        "tool_counts": result["tool_counts"],
        "time": {
            "total_active": format_duration(total_active),
            "total_active_seconds": total_active,
            "total_wall": format_duration(total_wall),
            "total_wall_seconds": total_wall,
            "sessions": time_breakdown,
        },
        "conversation": conversation,
    }

    out_path = OUTPUT_DIR / f"{date_str}.json"
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nSessions: {result['session_count']}")
    print(f"Entries: {len(entries)}")
    print(f"Active time: {format_duration(total_active)} (wall time: {format_duration(total_wall)})")
    print(f"\nPer session:")
    for sid, t in time_breakdown.items():
        print(f"  {sid}: {t['start']} – {t['end']} | active: {t['active']} | wall: {t['wall']}")
    print(f"\nTop tools: {', '.join(f'{k}({v})' for k, v in list(result['tool_counts'].items())[:5])}")
    print(f"Saved to: {out_path}")
    print(f"\nTo post to Notion, open Claude Code and say: 'log today'")


if __name__ == "__main__":
    main()
