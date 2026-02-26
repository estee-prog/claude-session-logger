---
name: session-logger
description: Use when the user asks to log their Claude Code session, says "log today", or at end of session when reminding about logging. Also use on Mondays for weekly summaries and 1st of month for monthly summaries.
---

# Session Logger

Log Claude Code activity to a Notion database with rich, structured content.

## Setup (First-Time Users)

Before using this skill, users must:

1. **Have Notion MCP connected** in Claude Code
2. **Create a Notion database** with these properties:
   - `Session` — Title property
   - `Date` — Date property
   - `Focus` — Select property with options: `Setup`, `Coding`, `Debugging`, `Plugin Management`, `Planning`, `Research`, `Refactoring`, `Deployment`
   - `Status` — Select property with options: `Todo`, `In Progress`, `Done`
   - `Summary` — Text property (one-liner)
3. **Save config to memory** — Add to `~/.claude/projects/*/memory/MEMORY.md` or `CLAUDE.md`:

```markdown
## Session Logger Config
- **Database URL:** https://www.notion.so/YOUR_DATABASE_ID
- **Data source ID:** YOUR_DATA_SOURCE_ID
- **Timezone:** YOUR_TIMEZONE (e.g. SGT, PST, EST)
```

To find your data source ID, ask Claude to fetch your database URL — the `collection://` ID in the response is your data source ID.

## Daily Log

### Before Creating a New Page

**Always search TWICE before creating** to avoid duplicates:
1. General search: `Claude Code Activity - DD MMM YYYY` (today's date)
2. Data source search: same query with `data_source_url` set to `collection://YOUR_DATA_SOURCE_ID`
- If found in either search → **update** the existing page (merge new activities, update Summary, refresh timestamp)
- If not found in both → **create** a new page

### Page Format

**Title:** `Claude Code Activity - DD MMM YYYY` (e.g. "Claude Code Activity - 23 Feb 2026")

**Properties:**
- `Session`: Same as title
- `Date`: Today's date
- `Focus`: Best-fit category based on session activities
- `Status`: `Done` (or `In Progress` if session ongoing)
- `Summary`: One concise sentence covering key activities

**Content structure:**

```markdown
## Category Name
- Bullet point describing activity or decision
- Include **bold** for tool/project names, `backticks` for code/file references
- Document decisions and pivots (e.g. "Pivoted approach: rewrote script to...")

### Sub-heading (if category has distinct sub-topics)
- More details under sub-topic

## Another Category
- Activities grouped by topic, not chronology

---
*Last updated: DD MMM YYYY, HH:MM AM/PM TIMEZONE*
```

### Content Guidelines

- **Group by category** with `##` headings (e.g. Project Work, Debugging, Setup, Refactoring)
- **Use sub-headings** (`###`) for deeper breakdowns within a category
- **Include technical details** — file paths, package names, commands, config specifics
- **Document reasoning** — not just what was done, but why and any pivots
- **Bold** tool/project names, `backtick` code references
- End with `---` separator then `*Last updated: DD MMM YYYY, HH:MM AM/PM TIMEZONE*`

### Combining Multiple Logs Per Day

When updating an existing page:
- Add new activities under existing category headings if they match
- Create new `##` headings for new categories
- Update the `Summary` property to cover all activities
- Refresh the `*Last updated*` timestamp
- Do NOT duplicate existing content

## End-of-Session Reminder

At the end of each conversation, if the user hasn't logged yet, ask:

> Want me to log today's session to Notion?

## Weekly Summary

On **Mondays**, remind the user:

> It's Monday — want me to generate last week's summary?

If yes:
1. Fetch all daily log pages from the past 7 days
2. Create a new page titled `Weekly Summary - DD MMM to DD MMM YYYY`
3. Content: Aggregate activities by category across the week, highlight key accomplishments
4. Properties: `Focus` = most common focus of the week, `Status` = `Done`

## Monthly Summary

On the **1st of each month**, remind the user:

> It's a new month — want me to generate last month's summary?

If yes:
1. Fetch all daily log pages from the previous month
2. Create a new page titled `Monthly Summary - MMMM YYYY` (e.g. "Monthly Summary - February 2026")
3. Content: High-level overview of the month's work, grouped by project/theme
4. Properties: `Focus` = most common focus of the month, `Status` = `Done`
