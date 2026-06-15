---
name: session-logger
description: Use when the user says "logout", "log", "/log", asks to log session, save session, or at end of session. Saves a structured session summary to Notion AI Session Log. All properties MUST be filled.
---

# Session Logger

Log Claude Code activity to the **📔 Estee AI Session Log** database in Luna Life Notion.

## Config

- **📔 Estee AI Session Log** (default): `e9d32cbdfd7c4cc9be7ff2eeeb743155` | data source: `a0880844-8256-42ea-b204-a8ba21502627`
- **📔 Team AI Session Log** (for team): `ec5b2290-4ad7-4abe-8b57-9ef87752d909` | data source: `8fafe290-5356-40aa-8eb6-21aa28683819`
- **📋 AI Projects** data source: `f21d69c2-a880-4baa-a72e-369433ff9c9b`
- **✅ AI Tasks** data source: `edaf62b1-f6ae-4229-a086-8c48018b3a7b`
- **🧠 AI Learning Log**: `d4370b64402f4fa7805972099a703d51` | data source: `443be4d2-55ed-4318-997b-2f2757d4290b`
- **Timezone:** SGT (UTC+8)
- **Person:** Read `~/.claude/skills/notion-config.md` → `Notion User ID (Luna Life workspace)`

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
| Person | people | MANDATORY | Read from `~/.claude/skills/notion-config.md` → Luna Life User ID |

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

Search `📔 Estee AI Session Log` for today's date before creating:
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

### Step 4.5: Reflect into AI Learning Log (AUTOMATIC — do NOT ask)

Session logging is **record + reflect, in one pass**. Before reporting, reflect on whether this session hit anything worth learning from — so the same mistake never repeats across projects (this exists to break the death-loop where the same bug gets re-made).

**What qualifies** (scan the whole session):
- Bugs / errors that were fixed
- Unexpected platform or API behaviour (gotchas)
- Wrong assumptions that cost time
- Config traps, architecture decisions, reusable patterns

Skip trivial typos and one-off slips with no transferable lesson. Each entry must teach something that prevents a future repeat.

**Two-tier reflection — both, with division of labour:**

**Tier 1 — Notion 🧠 AI Learning Log (the archive + per-project lookup).**
For each qualifying item, auto-create a row via `notion-create-pages` with `parent: {"data_source_id": "443be4d2-55ed-4318-997b-2f2757d4290b"}`, passing BOTH `properties` (metadata) and `content` (the Chinese page body) in the SAME call. Batch all entries in one call. **Do NOT ask first — write automatically.**

**Properties = metadata ONLY.** The CEO is non-technical and reads Chinese — the detail goes in the page BODY, never in properties:

| Property | How to fill |
|----------|-------------|
| Issue Title | Chinese, 中文为主 but keep technical terms in English (CDN, Supabase, Vercel, RLS, yt-dlp, Whisper…). Short & scannable. |
| Project | SELECT — one of: `Luna Dashboard` / `XHS to Notion` / `Personal AI Agent` / `Estee Life` / `Brand Studio` / `Transcriber` / `Luna Life` / `Other` |
| Project Link | RELATION to 📋 AI Projects — pass the matching project page URL (same page as this session's Project relation). Skip only if no project page exists. Drives the project page's synced "Learning Log" list. |
| Category | `Bug` / `Gotcha` / `API Quirk` / `Architecture` / `Pattern` / `Config` |
| Date | today via `date:Date:start` (`YYYY-MM-DD`) |
| Tags | `Chrome Extension` / `Notion API` / `Groq` / `Supabase` / `Vercel` / `Next.js` / `Telegram` / `Python` / `Other` |

> ⚠️ **multi_select format:** pass `Tags` as a single value (`"Notion API"`) or, for multiple, as separate array items. NEVER comma-join into one string (`"A, B"`) — that creates one broken option.

**Page body (`content`) = Chinese, exactly these 3 markdown sections** (this is where Root Cause / Solution / Anti-Pattern live now — NOT in properties):
- `## 🐛 根本原因` — 为什么会发生，真正的根因不是症状；技术名词/代码保留英文。
- `## ✅ 解决方法` — 具体怎么修，能照着做。
- `## 🚫 下次别这样` — 写成一条规则，「别…」开头。

**Tier 2 — MEMORY.md (the only layer auto-loaded next session — this is what actually changes behaviour).**
Notion is NOT loaded into context automatically, so a Notion-only entry can't stop a death-loop. If a lesson is **recurring, cross-project, or behaviour-level** (the kind that causes rework), ALSO distill it into ONE line in MEMORY.md so it's in context every session, before the mistake can recur. Project-specific traps stay in Notion only — pulled on demand by querying the Learning Log (filtered by that project) when work on it begins, not re-scanned every session.

**Tell the user what was logged** (don't ask, just report):
> 反省了一下，写了这 X 个坑进 🧠 AI Learning Log：
> - [Issue Title 1]
> - [Issue Title 2]
> 不够的话跟我讲。

If nothing qualifies, say "这次没踩到值得记的坑" and move on.

**Fallback:** if Notion MCP is down, append entries to `~/notion-fallback-YYYY-MM-DD.md` — do NOT skip silently.

### Step 5: Verify and Report

After creating/updating:
1. Confirm page created successfully
2. Print the Notion URL
3. List all properties filled — there should be NONE empty
4. Confirm Learning Log reflection done (entries logged, or "none qualified")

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
- [ ] Reflected into 🧠 AI Learning Log (auto, no asking) — entries logged or "none qualified"; recurring/cross-project lessons also distilled into MEMORY.md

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
