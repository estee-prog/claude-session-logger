---
name: brand-studio-video
description: Use when processing Alvin's packaging theory video into the Brand Studio /theory page (any of the 7 dimensions — color/shape/symbol/naming/layout/material/series). Triggers — "处理 Alvin 视频", "video→theory", "把这支理论视频做进 Brand Studio", a packaging video path + "theory". Runs the proven $0 pipeline: local whisper → contact-sheet identity-verify → portrait crop/vstack → service-role upload → theories → coverage audit.
---

# Brand Studio — Video → Theory Pipeline

Turn one of Alvin's packaging-theory videos into a Brand Studio `/theory` dimension page
(theory text + verified example photos + captions + 7-dim ai_tags). Proven on 5+ videos.
**全程 $0 — local faster-whisper, never touches OpenAI API.**

## 0. READ FIRST
- **Full detailed playbook (authoritative):** `~/projects/packaging-hub/docs/video-theory-pipeline.md` — read it before starting; it has exact ffmpeg flags, whisper params, and every hard-won gotcha.
- This SKILL is the orchestration checklist + the traps that cost the most rework.

## Config / key facts
- **Project:** `~/projects/packaging-hub/` · prod https://luna-brand-studio.vercel.app/theory
- **Supabase:** "Luna Brand Studio" (`crjpdorigfvdjxeglrcb`) — NOT shared Luna DB. Service role key in `~/projects/packaging-hub/.env.local`. Use `npx tsx --env-file=.env.local`.
- **7 dimension keys:** `color / shape / symbol / naming / layout / material / series`.
  - `naming` = Name定位 + Content (content/keyword merged in). `layout` = 排版 + Font (font merged in).
  - ⚠️ Keys `font` and `content` are ABOLISHED — API rejects them.
- **`source` DB constraint:** `uploaded` / `video_extract` / `scraped`. Video frames → `video_extract`. Web official product images → `scraped`. UI upload → `uploaded` (AVOID: triggers PAID analyze).
- **Theory page example card = `h-40 w-32` (128×160, ratio 0.8) + `object-contain`** — this drives crop aspect (see step 5).

## Pipeline

### 1. Confirm the dimension FIRST
The prompt may mislabel the video (naming轮 prompt said "layout" but video was `naming`). Before any work, confirm `dimension key` with the user. Wrong key = wrong page + rework.

### 2. Transcribe (background, $0)
`ffmpeg -i <video> -vn -ac 1 -ar 16000 audio.wav` → faster-whisper `WhisperModel("small","cpu","int8")`, `language="zh", vad_filter=True`. Run with `KMP_DUPLICATE_LIB_OK=TRUE nohup ... &` and **poll the `DONE` marker yourself** (the background wrapper returns "completed" early). ~0.3–0.6x realtime. Do step 3 while it runs.
- whisper repetition-loop on noise → add `condition_on_previous_text=False, no_repeat_ngram_size=3, compression_ratio_threshold=2.2`.

### 3. Product timeline = contact sheets (NEVER timestamp-guess)
`-vf "fps=1/5,scale=240:-1,tile=6x5"` → read each sheet, note when each package appears. Interval-formula guessing was off 15–30s and caused a full redo.

### 4. ⚠️ Zoom-verify EVERY product identity
Hi-res frame → tight crop `crop=W:H:X:Y,scale=900:-1` → Read the label. First-glance ID is often WRONG (past misIDs: tonic→香氛, アリナミン→Asahi, W→MDC, ウコン玻璃→铝罐, "blad"→blood). Multi-product or small-in-frame frames → swap for a clean single-product frame.

### 5. ⚠️⚠️ Crop hero photos as TALL PORTRAIT (ratio < 0.8)
Card is 0.8 portrait + object-contain. **ratio < 0.8 (tall) → fills card = clear. ratio ≥ 0.8 (square/wide) → squashed into a thin band + white bands = small & blurry** (this cost 4 rounds of user pushback). Target **0.55–0.75**, package filling the frame.
- Boxes are naturally tall — easy.
- **Wide sachets/pouches**: a single one can never fill a portrait card → `ffmpeg -i a.jpg -i b.jpg -filter_complex vstack=inputs=2` two related packages (series pair / competitor pair); `scale=600:-1` both first to equal width. Bonus: reinforces series/competitor narrative.
- Crop off Alvin's face where possible; if no clean face-free frame, keeping the face is fine as long as the package is clear & complete.

### 6. Upload via service-role tsx (NEVER UI)
One script inserts each photo with ALL fields at once: `status:'published', source:'video_extract', brand_name, product_name, country, notes (caption), positioning, keywords, ai_tags`. Pattern: `scripts/upload-<dim>-round.ts` reading a JSON manifest (put Chinese in the JSON, not in .py, to dodge encoding errors).
- **caption (`notes`)**: `[video mm:ss] <Alvin 的设计点>`. Bad examples → `keywords` MUST contain 「反例」 (page auto-splits ✅好例子/❌反例 by this).
- **ai_tags = 7-dim**: `{color:{base,significant,accent}, shape, symbol, naming, layout, material, series}`. Fill the current dimension richly; fill others where visible; leave unknown blank — don't invent.

### 7. Theories
Insert `dimension:<key>, title, content, example_photo_ids`. Content structure = **规则 + 为什么 + 好例子怎么做 + 反例错在哪** (an AI prompt learns directly from this text). One photo can be referenced by multiple theories (shared pool).

### 8. ⚠️ Coverage audit (do NOT skip — users catch misses)
After the first pass, re-read the **full transcript** and list EVERY package Alvin physically held / pointed at / named. Cross-check against what's uploaded. **Most-missed: verbal-only mentions, printout/screenshot examples, and items buried in a long whisper dead-air ("呃呃呃") run.** (naming轮 missed Venus + 通信王 exactly this way; series轮 missed a cross-category pair.)

### 9. Content review + transcript archive
Verify each fact against transcript CONTEXT (single lines unreliable). Clean whisper garbage. **Don't copy Alvin's mispronunciations / brand mix-ups** — caption the accurate design point, mark uncertain ones `TBC` for Alvin. Save full transcript → `docs/alvin-<topic>-video-transcript-YYYY-MM-DD.txt`.

### 10. Replacing / swapping images (cache-safe)
API has no "replace image" endpoint, and **overwriting the same `storage_path` is stale on normal refresh** (public URL `cache-control: max-age=3600`). Correct: upload to a NEW path (`${id}-v2.jpg`) + `update photos.storage_path`. Keeps id / metadata / theory links.

### 11. Web-sourcing images (when user wants printout/verbal examples shown)
For examples Alvin only showed as Google screenshots or said verbally: WebSearch → WebFetch the official/retailer page for a direct image URL → curl download → Read-verify → crop → upload with `source:'scraped'`. Self-brand / unfindable → keep text-only + TBC.

## ✅ Verify before claiming done
- Each new photo returns HTTP 200 at the page's REAL public URL (no `?v=` cache-bust param — that bypasses the very cache the user hits).
- `distinct linked photo ids == uploaded` (no orphans; no theory pointing at a deleted image).
- **User hasn't confirmed visually → it's not done.** Don't declare "verified ✅" from a proxy check.

## After done
- Update `~/.claude/.../memory/brand-studio.md` dimension-progress line (theories + photo count + key facts + per-video gotchas).
- Remind user to `/session-logging`.

## Reusable scripts (packaging-hub/scripts/, copy + adapt per dimension)
- `upload-<dim>-round.ts` — service-role insert published photos + ai_tags from a JSON manifest.
- `replace-<dim>-imgs.ts` — swap images to NEW storage_path (cache-safe).
- `upload-<dim>-web.ts` — web-sourced (`scraped`) images appended to existing theories.
