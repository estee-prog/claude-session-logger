---
name: session-logger
description: Use when the user says "logout", "log", "/log", asks to log session, save session, or at end of session. Saves a structured session summary to Notion AI Session Log. All properties MUST be filled.
---

# Session Logger

Log Claude Code activity to the **📔 My AI Session Log** database in Luna Life Notion.

## Config (read from MEMORY.md)

- **📔 My AI Session Log** (default): `e9d32cbdfd7c4cc9be7ff2eeeb743155` | data source: `a0880844-8256-42ea-b204-a8ba21502627`
- **📔 Team AI Session Log** (for team): `ec5b2290-4ad7-4abe-8b57-9ef87752d909` | data source: `8fafe290-5356-40aa-8eb6-21aa28683819`
- **📋 AI Projects** data source: `f21d69c2-a880-4baa-a72e-369433ff9c9b`
- **✅ AI Tasks** data source: `edaf62b1-f6ae-4229-a086-8c48018b3a7b`
- **Timezone:** SGT (UTC+8)

## Database Schema — ALL Properties MUST Be Filled

| Property | Type | Required | How to fill |
|----------|------|----------|-------------|
| Session Title | title | MANDATORY | Format: `Session: YYYY-MM-DD — [Short Topic]` |
| Date | date | MANDATORY | Today's date + time (SGT) |
| Project | relation | MANDATORY | Link to Projects DB — NEVER leave empty |
| Task | relation | IF EXISTS | Link to Tasks DB — search and link if matching task found |
| Duration (hrs) | number | MANDATORY | Auto-calculated from session start |
| Summary | rich_text | MANDATORY | 3-5 index sentences (for AI search) |
| Lesson Learned | rich_text | MANDATORY | Key takeaway — if routine, write "Routine session" |
| Key Decisions | rich_text | MANDATORY | Top decisions made |
| Next Steps | rich_text | MANDATORY | What to do next session |
| Contributor | select | MANDATORY | Always `Claude Code` |
| Source | select | MANDATORY | Always `Claude Code` |
| Model | select | MANDATORY | `Haiku` / `Sonnet` / `Opus` (dominant model used) |
| Type | select | MANDATORY | `Build` / `Debug` / `Analysis` / `Planning` / `Research` / `Content` / `Admin` |
| Tags | multi_select | MANDATORY | At least one tag |

### Tags Options
`Workflow`, `Feature`, `Bug Fix`, `Research`, `Content`, `Planning`, `Admin`, `Infrastructure`

---

## Execution Flow

### Step 0: Calculate Session Duration

```bash
START=$(cat ~/.claude/.session_start 2>/dev/null)
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 -c "
from datetime import datetime
start = datetime.fromisoformat('$START'.replace('Z','+00:00'))
end = datetime.fromisoformat('$NOW'.replace('Z','+00:00'))
hrs = round((end - start).total_seconds() / 3600, 1)
print(f'Duration: {hrs} hours')
"
```

If `~/.claude/.session_start` doesn't exist, estimate from conversation length.

### Step 1: Analyze the Conversation

Review everything done this session:
- What features were built/fixed?
- What decisions were made?
- What was deployed?
- What failed or was rejected?
- What's pending?

### Step 2: Find Project (MANDATORY — Do NOT Skip)

**First:** Check `~/.claude/.current_project` for a project set this session:

```bash
cat ~/.claude/.current_project 2>/dev/null
```

- If found → use that project page URL directly, no need to search
- If not found → search `📋 AI Projects` DB (`f21d69c2-a880-4baa-a72e-369433ff9c9b`) via Notion MCP for a matching project

If still no match → ask user: "这个 session 是哪个 project 的？"

**NEVER leave Project empty.**

### Step 2.5: Find Task (Optional — Link If Exists)

Search `✅ AI Tasks` DB (`edaf62b1-f6ae-4229-a086-8c48018b3a7b`) for a task that matches what was worked on this session. If found → link it. If not → leave empty and note "No matching task found".

### Step 3: Check for Existing Page (Avoid Duplicates)

Search `📔 My AI Session Log` for today's date before creating:
1. General search: `Session: YYYY-MM-DD`
2. Data source search with `data_source_url: collection://acc4199a-00a2-4ff6-bd18-ac0fd36077fc`

If found → **update**. If not → **create**.

### Step 4: Create/Update the Session Page

**Title:** `Session: YYYY-MM-DD — [Main Topic]`

**Page body — Decision-Focused format (NOT a changelog):**

> ⚠️ Session Log is NOT a changelog! Don't just list actions (did A, did B, did C).
> Write a decision log + context. Anyone reading in future with zero context should understand WHY the system looks the way it does.

```
## 1. [Topic Name] — [One-sentence description]

### Discussion Process
What problem or goal prompted this? What context led to this discussion?

### Decision
Which approach was chosen? Why?

### Rejected Alternatives
❌ [Option A] — [Why not chosen]
❌ [Option B] — [Why not chosen]
(Prevents repeating the same mistakes in future)

### Standards Established
What new rules/conventions were created?

### Execution
What was actually done (brief bullet points)

### Pitfalls Encountered
What went wrong? What was tried and reverted?

---

## 2. [Next Topic] — [One-sentence description]
[Same structure]

---

## New Skills / Standards Established
| Standard | Details |
|----------|---------|
| [Name] | [Specific details] |

## Lesson Learned
1. [Transferable takeaway — not project-specific]
2. [Another lesson if applicable]

## Next Session TODO
- [ ] [Specific task with enough context to pick up cold]
- [ ] [Another task]
```

**Writing principles:**
- Decision + context is more valuable than action
- Rejected alternatives are as important as the chosen approach
- Never write only frameworks ("Defined storage logic") — write the specific details
- Pitfalls section prevents future Claude from repeating the same mistakes

### Step 5: Verify and Report

After creating/updating:
1. Confirm page created successfully
2. Print the Notion URL
3. List all properties filled — there should be NONE empty

---

## Pre-Submit Checklist

Before creating the page, verify:
- [ ] Session Title is descriptive (not generic like "Session Log")
- [ ] Summary is 3-5 sentences (index-friendly for AI search)
- [ ] Contributor is `Claude Code`
- [ ] Source is `Claude Code`
- [ ] Tags has at least one tag
- [ ] Lesson Learned is filled
- [ ] Duration is calculated from session start
- [ ] Project relation is linked (NEVER empty)
- [ ] Key Decisions + Next Steps are filled

---

## Trigger Words

Activate when user says:
- **"logout"** — do NOT log out of any CLI tools! Just save session log
- "/log" / "log session" / "save session" / "log today"
- 要 log 今天的 session 吗？

## End-of-Session Reminder

At end of every conversation, ask:

> 要 log 今天的 session 吗？

## Combining Multiple Logs Per Day

When updating an existing page:
- Add new topics as new `##` sections
- Update Summary to cover all activities
- Do NOT duplicate existing content
- Refresh Next Steps
