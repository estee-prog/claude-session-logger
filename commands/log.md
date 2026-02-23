---
allowed-tools: Bash(python3:*), Bash(python:*)
description: Log your Claude Code session activity to Notion
---

Log today's Claude Code session activity to a Notion database.

Follow the `session-logging` skill instructions precisely:

1. Check for config at `~/.claude/session-logger.json`
   - If missing, run first-time setup: ask for Notion database URL, fetch schema via Notion MCP, save config
   - If present, load it

2. Determine the target date:
   - No argument: use today's date
   - Argument provided (e.g. `/log 2026-02-22`): use that date
   - ARGUMENTS: $ARGUMENTS

3. Parse conversation logs for the target date using the Python extraction script from the skill

4. Analyze the extracted conversation and generate:
   - Session title (using configured title_format)
   - One-line summary
   - Focus category (from schema select options)
   - Detailed markdown content grouped by topic
   - Last updated timestamp at the bottom

5. Search for an existing Notion page for that date to avoid duplicates

6. Create or update the Notion page using the configured data_source_id and schema mapping

7. Return the Notion page URL to the user
