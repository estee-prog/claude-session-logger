# Session Logger

Auto-log daily Claude Code activity to Notion. Track what's built, decisions made, time spent, progress.

## Progress: 90%

### Key IDs
- **📔 My AI Session Log** (default): `b08cef8c-28f5-40a7-b49b-8b78cd9f6000` | data source: `acc4199a-00a2-4ff6-bd18-ac0fd36077fc`
- **📔 Team AI Session Log**: `ec5b2290-4ad7-4abe-8b57-9ef87752d909` | data source: `8fafe290-5356-40aa-8eb6-21aa28683819`
- Workspace: Luna Life Notion (`95de2b67-b4dc-819b-9967-000362a2deda`)
- GitHub: `estee-prog/claude-session-logger`
- Old Nattome DB (deprecated): `d50c29d2-d81c-4a73-9e39-1440b837dfdf`

### Key Files
- Parser: `~/.claude-daily-log/daily_log.py`
- Exporter: `~/.claude-daily-log/export_session.py`
- Log format: `~/.claude/projects/-Users-boonshiting/memory/session-log-format.md`

### "Log today" = 3 updates
1. Session Log page in Notion DB
2. AI Projects Dashboard (time per project, progress %)
3. Each project page (daily activity log entry)

### How it works
- No Anthropic API needed — Claude Code itself summarises via Notion MCP
- Pepper-style format (executive summary, steps with badges, issues table)
- Dual-search before creating (general + data source) to prevent duplicates
- Launchd runs parser at midnight daily

### Blockers
- Notion Integration Token — needed for fully automated logging
- Old GitHub repo `estee-prog/session-logger` — needs manual delete

### Next Steps
1. Get Integration Token from workspace admin
2. Delete old GitHub repo
3. Submit to Claude Code plugin marketplace
4. Add PDF export to HTML exporter
