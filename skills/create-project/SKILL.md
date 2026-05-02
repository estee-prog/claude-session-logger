---
name: create-project
description: Use when user says "create project", "new project", "开新 project", or wants to start tracking a new project. Creates a page in AI Projects DB and saves context for session logging.
---

# Create Project

Create a new project entry in **📋 AI Projects** in Luna Life Notion, then save the project context so session logging can auto-link to it.

## Config

- **📋 AI Projects** DB: `4a8d67a8d6f44a74a7b0eb40cbb95d6f` | data source: `f21d69c2-a880-4baa-a72e-369433ff9c9b`
- **Current project file:** `~/.claude/.current_project`

## Execution Flow

### Step 1: Gather Project Details

Ask the user for (one message, all at once):
- **Project Name** — what to call it
- **Brand** — `Luna Overnight` / `D'Coeur` / `Both`
- **Department** — `Ops & Supply Chain` / `Finance` / `R&D` / `HR` / `AI` / `Marketing - Luna Overnight` / `Marketing - D'Coeur`
- **Description** — one sentence on what this project is
- **Priority** — `🔴 Urgent` / `🟠 High` / `🟡 Medium` / `🟢 Low`

Optional (skip if user doesn't provide):
- Start Date, Due Date, Github URL, Deployed Result URL

### Step 2: Create Page in AI Projects

Use Notion MCP to create a page in `📋 AI Projects` with the collected details. Set Status to `Not started`.

### Step 3: Save Project Context

After the page is created, save the project page URL to `~/.claude/.current_project`:

```bash
echo "PAGE_URL_HERE" > ~/.claude/.current_project
```

This lets the session logger auto-link to this project without needing to search.

### Step 4: Confirm and Return URL

Report back:
1. Project created ✅
2. Notion URL (so user can open it)
3. "Session log 会自动 link 到这个 project"

## Trigger Words

- "create project" / "new project" / "开新 project" / "建 project"
- "我要开一个 project"
