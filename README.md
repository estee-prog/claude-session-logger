# Session Logger

Log your daily Claude Code activity to Notion with a single command.

## Install

```
/plugin install session-logger
```

## Prerequisites

- **Notion MCP** must be connected in Claude Code
  - Go to Claude Code Settings > MCP Servers
  - Add the Notion MCP connection

## Usage

```
/log              # Log today's session
/log 2026-02-22   # Log a specific date
```

On first run, you'll be asked for your Notion database URL. The plugin auto-detects your database schema and maps properties automatically.

## What it does

1. Parses your Claude Code conversation logs for the day
2. Generates a structured summary (title, focus area, detailed breakdown)
3. Creates a Notion page in your database with the summary
4. Updates existing pages instead of creating duplicates

## Supported database properties

The plugin auto-detects and maps to your schema:

| Type | Usage |
|------|-------|
| Title | Session title (e.g. "Claude Code Activity - 23 Feb 2026") |
| Date | Session date |
| Select | Focus area / category |
| Status | Completion status |
| Rich Text | One-line summary |

## Export Sessions as HTML

Share your full conversation history with anyone — no Notion required.

```bash
# Export by date
python3 scripts/export_session.py 2026-02-25

# Export today
python3 scripts/export_session.py today

# Export a specific session file
python3 scripts/export_session.py ~/.claude/projects/-Users-boonshiting/abc123.jsonl
```

Generates a self-contained HTML file with a clean chat-style layout (your messages on the right, Claude on the left). Open in any browser, share via email or WhatsApp.

Output: `~/.claude-daily-log/exports/session-YYYY-MM-DD.html`

## Configuration

Config is saved at `~/.claude/session-logger.json` after first run. Edit it to change:

- `title_format` — customize the title pattern
- `database_url` — point to a different database

To reset, delete the config file and run `/log` again.

## License

MIT
