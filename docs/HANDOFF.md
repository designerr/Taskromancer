# Taskromancer — handoff from the claude.ai chat (Nov 6 – Dec 3, 2026)

Everything was built in one long claude.ai conversation, in Ukrainian. This file carries over what matters. Current version: **2.2.2**.

## Where it came from
- Started as a concept made with ChatGPT (see `docs/reference/concept-1-structure.txt` and `concept-2-rpg.txt`) and two pictures: a hand-drawn mockup (timer left, project → task list right) and a "Time Calculator" reference (`docs/reference/`).
- The owner chose **Dark Fantasy**: "a necromancer sends skeletons; really you do tasks". Later grew to 10 theme packs.
- The randomizer is a port of his own Python app `Retro_Token_Mixer_V8_0_Stable.py` (`docs/reference/`), including its sounds.

## What exists (by tab)
- **Left column**: big timer (Play/Pause = Space, Cut = C keeps going, Stop = S), pixel scene with minions (one per 15 min of work; at the daily limit, 8 h by default, the scene turns to evening), Sessions tab (Pomodoro-like rounds), **Harvested time**: cut pieces waiting to be given to quests; split with draggable dividers.
- **Quest Board**: projects → quests → objectives, estimates (green / yellow ≥80% / red over), Jira link, notes, colours, emoji, freeze into "The Crypt", drag to reorder quests, objectives and projects.
- **Campaigns**: long goals with deadline and steps, optionally live-linked to a project.
- **Habits**: Loop Habit Tracker style (screenshot in reference): tick / skip / number, strength score, calendar, streaks, frequency.
- **Time**: Day (report, time log where every allocation can be fixed, moved, sent back or removed, manual time entry, calculator) / Week / Month / Year / All (stacked charts by project, heatmap of 12 months).
- **Notes**: rich text (bold…, checklists, images, file links, Telegram-style web links with Ctrl+K), categories, pins, width per note, Library of all linked files and folders inside Notes.
- **Boards**: PureRef-like reference canvas: paste/drop (also straight from websites, picks the full-size image from Pinterest, ArtStation, Google etc.), Figma-like crop, rotate, flip, pack, align, groups, B/W, export, **Ctrl+C copies to clipboard**, mind-map ideas with connections and auto-arrange, real notes placed on the board (same note everywhere), full view, pop-out always-on-top window.
- **Atlas**: hex map (pixel tiles 56×64, edges 2:1, rows 50 px apart, drawn at 1.5×), custom PNG tiles (file name = terrain), quests per region, fog of war, conquest, loot, routes, markers, achievements.
- **Randomizer**: deck library (txt files, a watched folder), formulas = slots (deck + amount + label; amount 0 = off), locks stored in the formula, brief template with `{Slot}` and `[optional parts]`, image-folder slots, daily prompt (up to 3 options a day, journal note, drawings counter, optional habit link), achievements at 1/3/5/10/100/250/365 drawings.
- **Everywhere**: Undo/Redo (Ctrl+Z, Ctrl+Alt+Z / Ctrl+Shift+Z / Ctrl+Y), Ctrl+K palette (search, actions, Alt+Enter note, Shift+Enter quest to Inbox), first-run setup with feature checkboxes, simple-mode presets, higher contrast, calm mode, interface size, top line = phrase / daily prompt / both / nothing.
- **Desktop only**: tray, close dialog, autostart (remembered across updates), mini timer window, auto-update from GitHub Releases, hourly + daily backups in `%AppData%\com.taskromancer.app\backups`, copies to a cloud folder (keep N), forgot-timer and away-time reminders (uses Windows idle time).

## Decisions the owner made (keep them)
- Tabs stay as tabs, just wider (full-width layout); Report+Stats merged into Time; Library inside Notes.
- Habits: link to the daily prompt is optional.
- Jira: his Jira is Cloud (`mind-studios.atlassian.net`; links can look like `…/boards/1756?selectedIssue=MG-1662`), sometimes other clients' Jiras or other services. **Agreed plan: do it through MCP first** (Claude + Atlassian connector writes worklogs), build an in-app Jira sync only if MCP is not enough. If built: preview with editing before Send, tokens in Windows Credential Manager (survive updates), several connections, profiles with schedule and rules.
- Releases: small, one area at a time.

## Open list (next steps)
1. **Board selection bug (reported Nov 27, unconfirmed after fix):** on desktop, left click could not select or drag anything on a board. Could not reproduce in a browser. 2.2.2 added: forget a "stuck" Space after window blur or >1.5 s without key repeat; stop forcing window zoom at 100%. Ask whether it still happens, the Windows display scale, whether the selection frame and right click work.
2. **High contrast "did something awful with scale/placement"** (Nov 25). Likely the same zoom call as above (fixed in 2.2.2 by not touching zoom at 100%). Confirm.
3. **MCP server for Claude** (next planned release): a small local server in the app (localhost only, secret key) + an MCP server Claude Desktop / Claude Code starts; tools like "what did I do this week", add quest / note, log time, roll a formula; read-only vs allow-changes switch in Settings; one-click install into Claude Desktop config if possible. Then test logging Jira worklogs through Claude.
4. In-app Jira sync — only if still wanted after 3.
5. Smaller ideas not done yet: templates for projects/quests, tags and @mentions in notes, settings search, cleanup of unused board image files, custom unit sprites (PNG with 2 frames, like the tile manager), signed installer (no blue SmartScreen warning).

## Things learned the hard way
- Shortcuts must use the physical key (`keyOf(e)`), the owner often has the Ukrainian layout on.
- Old Windows 10 fonts lack newer emoji (🪙🪵🪦🪓 showed as boxes), avoid emoji newer than Unicode 12 in the UI.
- In WebView2, `pointer capture` retargets dblclick to the stage; use `elementFromPoint`.
- Window commands in Rust must be `async` (deadlock on Windows otherwise); `dragDropEnabled=false` so HTML drag and drop works.
- Undo used to lose unsnapped changes (two notes were lost); that is why every handler is wrapped in `tracked`.

## Owner's own tools
- Aseprite MCP is connected on his computer (working folder `C:\tools\aseprite-mcp`). There is a layered hex tile template `taskromancer_hex_tile_template.aseprite` there (56×88: 16 px overhang, 64 px hex, 8 px cliff; layers: guides, `TILE (export this)` group with cliff, ground, details, tall objects, light). The PNG kit is in `docs/reference/taskromancer-hex-kit.zip`.
