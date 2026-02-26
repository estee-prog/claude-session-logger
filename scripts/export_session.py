#!/usr/bin/env python3
"""
Claude Code Session Exporter
Converts JSONL conversation logs into clean, shareable HTML chat transcripts.

Usage:
    python3 export_session.py <date>           # Export all sessions for a date (YYYY-MM-DD)
    python3 export_session.py <jsonl-file>     # Export a specific session file
    python3 export_session.py today            # Export today's sessions

Output: ~/.claude-daily-log/exports/session-<date>.html
"""

import json
import sys
import re
import html
from datetime import datetime, timezone, timedelta
from glob import glob
from pathlib import Path

LOGS_DIR = Path.home() / ".claude" / "projects"
EXPORT_DIR = Path(__file__).parent / "exports"
SGT = timezone(timedelta(hours=8))


def find_session_files(target):
    """Find JSONL files matching a date string or file path."""
    target_path = Path(target)
    if target_path.exists() and target_path.suffix == ".jsonl":
        return [target_path]

    if target == "today":
        date_str = datetime.now(SGT).strftime("%Y-%m-%d")
    else:
        date_str = target

    files = []
    for jsonl_path in sorted(glob(str(LOGS_DIR / "*" / "*.jsonl"))):
        p = Path(jsonl_path)
        has_match = False
        with open(p, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                ts = entry.get("timestamp", "")
                if ts.startswith(date_str):
                    has_match = True
                    break
        if has_match:
            files.append(p)
    return files


def parse_session(filepath, date_filter=None):
    """Parse a JSONL file into a list of chat messages."""
    messages = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            ts = entry.get("timestamp", "")
            if date_filter and not ts.startswith(date_filter):
                continue

            entry_type = entry.get("type")

            if entry_type == "user":
                content = entry.get("message", {}).get("content", "")
                if isinstance(content, str) and content.strip():
                    messages.append({
                        "role": "user",
                        "text": content.strip(),
                        "timestamp": ts,
                    })
                elif isinstance(content, list):
                    text_parts = []
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                        elif isinstance(block, str):
                            text_parts.append(block)
                    combined = "\n".join(text_parts).strip()
                    if combined:
                        messages.append({
                            "role": "user",
                            "text": combined,
                            "timestamp": ts,
                        })

            elif entry_type == "assistant":
                content = entry.get("message", {}).get("content", [])
                text_parts = []
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text", "").strip()
                            if text:
                                text_parts.append(text)
                elif isinstance(content, str) and content.strip():
                    text_parts.append(content.strip())

                if text_parts:
                    messages.append({
                        "role": "assistant",
                        "text": "\n\n".join(text_parts),
                        "timestamp": ts,
                    })

    return messages


def format_timestamp(ts_str):
    """Convert ISO timestamp to readable SGT time."""
    if not ts_str:
        return ""
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        dt_sgt = dt.astimezone(SGT)
        return dt_sgt.strftime("%I:%M %p")
    except (ValueError, TypeError):
        return ""


def markdown_to_html(text):
    """Basic markdown to HTML conversion (no external deps)."""
    text = html.escape(text)

    # Code blocks (``` ... ```)
    def replace_code_block(match):
        lang = match.group(1) or ""
        code = match.group(2)
        lang_label = f'<span class="code-lang">{lang}</span>' if lang else ""
        return f'<div class="code-block">{lang_label}<pre><code>{code}</code></pre></div>'

    text = re.sub(r"```(\w*)\n(.*?)```", replace_code_block, text, flags=re.DOTALL)

    # Inline code
    text = re.sub(r"`([^`]+)`", r'<code class="inline-code">\1</code>', text)

    # Bold
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    # Italic
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)

    # Headers
    text = re.sub(r"^### (.+)$", r"<h4>\1</h4>", text, flags=re.MULTILINE)
    text = re.sub(r"^## (.+)$", r"<h3>\1</h3>", text, flags=re.MULTILINE)
    text = re.sub(r"^# (.+)$", r"<h2>\1</h2>", text, flags=re.MULTILINE)

    # Bullet lists
    text = re.sub(r"^- (.+)$", r"<li>\1</li>", text, flags=re.MULTILINE)
    text = re.sub(r"(<li>.*?</li>\n?)+", lambda m: f"<ul>{m.group(0)}</ul>", text, flags=re.DOTALL)

    # Numbered lists
    text = re.sub(r"^\d+\. (.+)$", r"<li>\1</li>", text, flags=re.MULTILINE)

    # Links
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" target="_blank">\1</a>', text)

    # Line breaks (preserve paragraph spacing)
    text = re.sub(r"\n\n+", "</p><p>", text)
    text = re.sub(r"\n", "<br>", text)
    text = f"<p>{text}</p>"

    return text


def calculate_active_time(messages):
    """Calculate active working time from messages, excluding idle gaps >5min."""
    IDLE_THRESHOLD = 300
    timestamps = []
    for msg in messages:
        ts = msg.get("timestamp")
        if not ts:
            continue
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            timestamps.append(dt)
        except (ValueError, TypeError):
            continue
    timestamps.sort()
    if len(timestamps) < 2:
        return 0
    active = 0
    for i in range(1, len(timestamps)):
        gap = (timestamps[i] - timestamps[i - 1]).total_seconds()
        if gap <= IDLE_THRESHOLD:
            active += gap
    return active


def format_duration(seconds):
    """Format seconds into human-readable duration."""
    if seconds < 60:
        return f"{int(seconds)}s"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    if hours > 0:
        return f"{hours}h {minutes}min"
    return f"{minutes}min"


def generate_html(messages, date_str, session_files):
    """Generate a complete self-contained HTML page."""
    if not messages:
        return None

    first_ts = messages[0]["timestamp"]
    last_ts = messages[-1]["timestamp"]
    user_count = sum(1 for m in messages if m["role"] == "user")
    assistant_count = sum(1 for m in messages if m["role"] == "assistant")
    active_seconds = calculate_active_time(messages)
    active_display = format_duration(active_seconds)

    try:
        dt = datetime.fromisoformat(first_ts.replace("Z", "+00:00")).astimezone(SGT)
        date_display = dt.strftime("%A, %d %B %Y")
    except (ValueError, TypeError):
        date_display = date_str

    start_time = format_timestamp(first_ts)
    end_time = format_timestamp(last_ts)

    # Build message bubbles
    bubbles_html = ""
    for msg in messages:
        role = msg["role"]
        text_html = markdown_to_html(msg["text"])
        time_str = format_timestamp(msg["timestamp"])
        role_class = "user-msg" if role == "user" else "assistant-msg"
        role_label = "You" if role == "user" else "Claude"

        bubbles_html += f"""
        <div class="message {role_class}">
            <div class="bubble">
                <div class="role-label">{role_label}</div>
                <div class="content">{text_html}</div>
                <div class="time">{time_str}</div>
            </div>
        </div>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Claude Code Session — {date_display}</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}

    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: #f0f0f0;
        color: #1a1a1a;
        line-height: 1.5;
    }}

    .header {{
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        color: white;
        padding: 28px 24px;
        text-align: center;
        position: sticky;
        top: 0;
        z-index: 100;
        box-shadow: 0 2px 12px rgba(0,0,0,0.15);
    }}

    .header h1 {{
        font-size: 20px;
        font-weight: 600;
        margin-bottom: 4px;
    }}

    .header .subtitle {{
        font-size: 13px;
        opacity: 0.8;
    }}

    .stats {{
        display: flex;
        justify-content: center;
        gap: 24px;
        margin-top: 12px;
        font-size: 12px;
    }}

    .stats .stat {{
        background: rgba(255,255,255,0.12);
        padding: 4px 12px;
        border-radius: 12px;
    }}

    .chat-container {{
        max-width: 800px;
        margin: 0 auto;
        padding: 20px 16px 40px;
    }}

    .message {{
        display: flex;
        margin-bottom: 16px;
    }}

    .user-msg {{
        justify-content: flex-end;
    }}

    .assistant-msg {{
        justify-content: flex-start;
    }}

    .bubble {{
        max-width: 85%;
        padding: 12px 16px;
        border-radius: 16px;
        position: relative;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }}

    .user-msg .bubble {{
        background: #d4a574;
        color: #1a1a1a;
        border-bottom-right-radius: 4px;
    }}

    .assistant-msg .bubble {{
        background: white;
        color: #1a1a1a;
        border-bottom-left-radius: 4px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }}

    .role-label {{
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 4px;
        opacity: 0.6;
    }}

    .content {{
        font-size: 14px;
        line-height: 1.6;
    }}

    .content p {{
        margin-bottom: 8px;
    }}

    .content p:last-child {{
        margin-bottom: 0;
    }}

    .content h2 {{
        font-size: 16px;
        margin: 12px 0 6px;
        color: #1a1a2e;
    }}

    .content h3 {{
        font-size: 15px;
        margin: 10px 0 4px;
        color: #1a1a2e;
    }}

    .content h4 {{
        font-size: 14px;
        margin: 8px 0 4px;
        color: #1a1a2e;
    }}

    .content ul, .content ol {{
        padding-left: 20px;
        margin: 6px 0;
    }}

    .content li {{
        margin-bottom: 3px;
    }}

    .content strong {{
        font-weight: 600;
    }}

    .content a {{
        color: #0f3460;
        text-decoration: underline;
    }}

    .code-block {{
        background: #1e1e2e;
        color: #cdd6f4;
        border-radius: 8px;
        padding: 12px 14px;
        margin: 8px 0;
        overflow-x: auto;
        position: relative;
    }}

    .code-block pre {{
        margin: 0;
        font-size: 12px;
        line-height: 1.5;
    }}

    .code-block code {{
        font-family: 'SF Mono', 'Fira Code', 'Cascadia Code', monospace;
    }}

    .code-lang {{
        position: absolute;
        top: 4px;
        right: 8px;
        font-size: 10px;
        color: #888;
        font-family: monospace;
    }}

    .inline-code {{
        background: rgba(0,0,0,0.06);
        padding: 1px 5px;
        border-radius: 4px;
        font-family: 'SF Mono', 'Fira Code', monospace;
        font-size: 13px;
    }}

    .user-msg .inline-code {{
        background: rgba(0,0,0,0.1);
    }}

    .time {{
        font-size: 10px;
        opacity: 0.45;
        margin-top: 4px;
        text-align: right;
    }}

    .footer {{
        text-align: center;
        padding: 20px;
        font-size: 12px;
        color: #888;
        border-top: 1px solid #ddd;
        max-width: 800px;
        margin: 0 auto;
    }}

    @media (max-width: 600px) {{
        .bubble {{ max-width: 92%; }}
        .header h1 {{ font-size: 17px; }}
        .stats {{ gap: 12px; flex-wrap: wrap; }}
    }}
</style>
</head>
<body>

<div class="header">
    <h1>Claude Code Session</h1>
    <div class="subtitle">{date_display} &middot; {start_time} – {end_time} SGT</div>
    <div class="stats">
        <span class="stat">{active_display} active</span>
        <span class="stat">{user_count} messages sent</span>
        <span class="stat">{assistant_count} responses</span>
        <span class="stat">{len(session_files)} session(s)</span>
    </div>
</div>

<div class="chat-container">
{bubbles_html}
</div>

<div class="footer">
    Exported from Claude Code &middot; {datetime.now(SGT).strftime("%d %b %Y, %I:%M %p")} SGT
</div>

</body>
</html>"""


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 export_session.py <date|today|file.jsonl>")
        print("  date:   YYYY-MM-DD (e.g. 2026-02-26)")
        print("  today:  export today's sessions")
        print("  file:   path to a specific .jsonl file")
        sys.exit(1)

    target = sys.argv[1]

    # Determine date filter
    if target == "today":
        date_filter = datetime.now(SGT).strftime("%Y-%m-%d")
    elif re.match(r"^\d{4}-\d{2}-\d{2}$", target):
        date_filter = target
    else:
        date_filter = None  # specific file, no date filter

    print(f"Finding session files...")
    files = find_session_files(target)

    if not files:
        print(f"No session files found for: {target}")
        sys.exit(1)

    print(f"Found {len(files)} session file(s)")

    all_messages = []
    for f in files:
        print(f"  Parsing: {f.name}")
        msgs = parse_session(f, date_filter)
        all_messages.extend(msgs)

    # Sort by timestamp
    all_messages.sort(key=lambda m: m.get("timestamp", ""))

    if not all_messages:
        print("No chat messages found.")
        sys.exit(1)

    print(f"Extracted {len(all_messages)} messages")

    date_str = date_filter or datetime.now(SGT).strftime("%Y-%m-%d")
    html_content = generate_html(all_messages, date_str, files)

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EXPORT_DIR / f"session-{date_str}.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"\nExported to: {out_path}")
    print(f"Open in browser: file://{out_path}")


if __name__ == "__main__":
    main()
