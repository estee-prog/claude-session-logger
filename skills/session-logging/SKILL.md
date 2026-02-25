---
name: session-logging
description: Use when the user asks to log their Claude Code session, says "log today", or at end of session when reminding them to log. Parses conversation logs and creates a Notion page summary.
---

# Session Logging

Log daily Claude Code activity to a Notion database.

## Prerequisites

- **Notion MCP** must be connected in Claude Code
- On first run, you will set up the target database

## Configuration

Config is stored at `~/.claude/session-logger.json`.

### First Run Setup

If no config file exists, walk the user through setup:

1. Ask: "What's your Notion database URL for session logs?"
2. Use `notion-fetch` to fetch the database and find the data source ID from `<data-source url="collection://...">` tags
3. Read the schema to identify available properties and their types
4. Save config:

```json
{
  "data_source_id": "<from fetch>",
  "database_url": "<user provided>",
  "schema": {
    "title_property": "<name of the title property>",
    "date_property": "<name of date property, if any>",
    "select_properties": {"<name>": ["option1", "option2"]},
    "status_property": "<name of status property, if any>",
    "text_properties": ["<names of rich_text properties>"]
  },
  "title_format": "Claude Code Activity - {DD} {MMM} {YYYY}"
}
```

5. Confirm with user: "Setup complete! I found these properties: [list]. I'll use [title_property] for the title, [date_property] for the date, etc. Run `/log` anytime to log your session."

### Loading Config

On subsequent runs, read `~/.claude/session-logger.json`. If the file exists, skip setup.

## Parsing Conversation Logs

Claude Code stores conversation logs as JSONL files in `~/.claude/projects/`.

### Finding Log Files

1. Identify project directories: `~/.claude/projects/*/`
2. Each directory contains `*.jsonl` files (one per session)
3. Filter entries by timestamp matching the target date

### JSONL Entry Types

Each line is a JSON object with a `type` field:

- **`user`** — User message. Extract: `entry.message.content` (string)
- **`assistant`** — Assistant response. Extract from `entry.message.content` (array):
  - `{type: "text", text: "..."}` — Text responses
  - `{type: "tool_use", name: "..."}` — Tool calls (track which tools were used)
- **`progress`** — Internal progress events. Skip.
- **`file-history-snapshot`** — File state snapshots. Skip.

### Filtering by Date

Each entry has a `timestamp` field (ISO 8601). Match entries where `timestamp` starts with the target date string (e.g. `"2026-02-23"`).

### Extracting Content

Use Bash to run a Python one-liner or inline script that:
1. Globs all `*.jsonl` files across all project directories
2. Filters entries by target date
3. Extracts user messages, assistant text responses, and tool names
4. Returns: session count, entry count, tool usage counts, and conversation text

Example extraction script:
```python
import json, sys
from glob import glob
from pathlib import Path
from collections import Counter

date = sys.argv[1]
lines, tools, sessions = [], Counter(), set()

for f in glob(str(Path.home() / ".claude/projects/*/*.jsonl")):
    for raw in open(f):
        try: e = json.loads(raw.strip())
        except: continue
        ts = e.get("timestamp", "")
        if not ts.startswith(date): continue
        sid = e.get("sessionId", "?")
        sessions.add(sid)
        if e.get("type") == "user":
            c = e.get("message", {}).get("content", "")
            if isinstance(c, str) and c.strip():
                lines.append(f"USER: {c.strip()[:300]}")
        elif e.get("type") == "assistant":
            for b in (e.get("message", {}).get("content") or []):
                if isinstance(b, dict):
                    if b.get("type") == "text" and b.get("text", "").strip():
                        lines.append(f"ASSISTANT: {b['text'].strip()[:500]}")
                    elif b.get("type") == "tool_use":
                        tools[b.get("name", "?")] += 1

print(json.dumps({
    "sessions": len(sessions),
    "entries": len(lines),
    "tools": dict(tools.most_common(15)),
    "conversation": "\n".join(lines)[:20000]
}))
```

## Creating the Notion Page

### Generating the Summary

After extracting the conversation, analyze it yourself to produce:

1. **Title** — Use the configured `title_format`. Default: `Claude Code Activity - DD MMM YYYY`
2. **Summary** — One-line description of the session (under 100 chars)
3. **Focus/Category** — If the schema has a select property, pick the best matching option from the configured options
4. **Content** — Detailed, professional markdown content (see Content Format below)
5. **Timestamp** — Add `*Last updated: DD MMM YYYY, HH:MM AM/PM*` at the bottom

### Content Format

The content should be written as a **comprehensive session report** that a non-technical manager or stakeholder can read to understand exactly what was accomplished, why decisions were made, what problems were encountered, and what's next. Think of it as a professional work report — not a changelog.

Do NOT just list tool calls or raw activity. Write a **narrative** that explains the purpose, process, outcome, and impact of each piece of work.

Structure the content using this template:

```markdown
## Executive Summary
One paragraph overview: what was the primary objective, what was achieved, and any key metrics.

Then include 3-5 key metrics as bold stat lines, e.g.:
**5** Sessions Completed | **927** Log Entries Parsed | **3** New Files Created

## Part 1 — [First Major Workstream]

### Step 1: [Action Title]                                          [Status: Completed/In Progress/Blocked]
Detailed narrative of what was done and why. Include:
- The goal or motivation for this step
- What was actually done (commands run, files created, tools used)
- The result or outcome
- Any relevant code snippets, file paths, or URLs

If there were errors or iterations, describe each attempt:

**Attempt 1:** What was tried → What went wrong → What was learned
**Attempt 2:** What was changed → Result

### Step 2: [Next Action]                                           [Status: Completed]
(same narrative structure)

## Part 2 — [Second Major Workstream]
(same structure with numbered steps)

## Results
If there are quantifiable outcomes, present them in a table:

| Metric | Value |
|--------|-------|
| Files created | 5 |
| Tests passing | 12/12 |
| Sessions parsed | 5 |

## Issues Encountered & Resolutions

| Issue | Cause | Resolution |
|-------|-------|------------|
| [Problem] | [Root cause] | [How it was fixed] |
| [Problem] | [Root cause] | [How it was fixed] |

## Key Decisions
- **[Decision]:** [Reasoning and trade-offs considered]
- Only include decisions that affect direction, architecture, or approach

## Next Steps
Numbered, actionable items in priority order:
1. **[Action]** — Specific description of what should happen next
2. **[Action]** — Why this matters and any dependencies
3. **[Action]** — Timeline if relevant

---
*Generated by Session Logger · Last updated: DD MMM YYYY, HH:MM AM/PM*
```

**Writing guidelines:**
- **Comprehensive narrative, not bullet soup** — Write full sentences that tell the story of the session
- **Show your work** — Include file paths, code snippets, command outputs where they add clarity
- **Status badges** — Mark each step as Completed, In Progress, or Blocked
- **Honest about failures** — Document what went wrong, not just what worked. Include debug cycles and pivots.
- **Quantify everything** — Numbers make progress tangible (files created, entries parsed, errors fixed)
- **Non-technical language** for summaries, technical detail in step descriptions
- **Include the "why"** — Don't just say "created X", explain why X was needed
- **Iterations matter** — If something took 3 attempts, show all 3. This demonstrates thoroughness.
- Aim for **500-1000 words** for a typical session, more for complex days

### Mapping to Database Properties

Map your generated data to the schema from config:

- **Title property** → session title
- **Date property** → target date (use `date:{property}:start` and `date:{property}:is_datetime` format)
- **Select properties** → best matching option for focus/category
- **Status property** → "Done" (or closest match from available options)
- **Text properties** → summary text

Use `notion-create-pages` with the `data_source_id` from config.

### Updating Existing Pages

Before creating, search for an existing page with today's date using `notion-search`. If found, use `notion-update-page` to update content instead of creating a duplicate.

## Workflow

When the user says `/log` or "log today":

1. Read config from `~/.claude/session-logger.json` (or run first-time setup)
2. Determine target date (today, or from argument like `/log 2026-02-22`)
3. Parse conversation logs for that date using the extraction script
4. If no logs found, tell the user and stop
5. Analyze the conversation and generate summary, focus, and content
6. Check for existing page for that date (to avoid duplicates)
7. Create or update the Notion page
8. Return the page URL to the user
