# Taskromancer — handoff from the claude.ai chat (Nov 6 – Dec 3, 2026)

Everything was built in one long claude.ai conversation, in Ukrainian. This file carries over what matters. Current version: **2.5.0**.

## 2.5.0 (Dec 5): Treasury, release 2 (section `treasury: release 2` right after release 1)
- **Owner's 3 notes from testing 2.4.0**: Albanian lek (ALL) and ~20 more currencies; a third rate source, the open currency-api (jsDelivr / pages.dev, EUR based), used for any currency the NBU and ECB tables lack (merged into that day's table, `rec.srcs[cur]` names the source; `rec.tried2` stops refetching). Splitting: dropping a category on a chip adds it to the split and keeps the chip in the Purse (`x.splitting`), parts are divided equally, “Done” or selecting something else ends it. Transfer / exchange **fee**: an extra expense tx with `link` = the move's id, in an auto-made “Bank fees” category (`cat.fee`); deleting the move deletes the fee.
- **Goals** (`tr.goals`): target + currency, optional date, optional monthly amount; monthly need = (target − saved before this month) / months left. Contributions are tx `kind:'goal'` (+ in / − out) with `goal`, `wallet`, `rate` (to the budget currency) and `grate` (to the goal currency). They do not change wallet balances (the money stays in the wallet) but count as spending of the month; the month plan includes each goal's planned share (Budget tab → “Savings goals” rows). Status ahead / on track / behind / reached, projected month from the last 3 months' pace, which wallets hold it.
- **Debts** (`tr.debts`): I owe / owed to me, money or an item, due date, partial repayments (`pays[]`). Money moving through a wallet is tx `kind:'debt'` (signed, changes the wallet only); a repayment can optionally be counted in the budget (expense in the Purse, or income with `noTithe`). A quiet line at the top 3 days before the due date, a count on the Debts sub-tab.
- **Wishlist** (`tr.wish`): price, link (reads og:title / og:image through `fetchText` + `fetchImageBytes`), picture (paste / drop / pick, stored like receipts), note, priority ★1–3, optional 30-day ripening (`b.wishCool` default for new ones), “fits into this month's free money” ✓, Bought → expense (`x.wish`), Save for it → goal.
- **Regular payments** (`tr.recur`): day of month, category, wallet, fixed or varying amount (expected = average of the last 3 payments), wait in the Purse as “Waiting for payment” until paid or skipped (`skip[month]`), history of 6 months, optional Windows reminder N days before at a time (`trRemindTick` every minute, `notified` = month).
- **Events** (`tr.events`): name, tag, budget, optional dates; expenses join by tag (Tags field, `#tag` in quick entry, or “Tag new expenses” = `b.evActive`). Spent by category.
- Sub-tabs Budget · Goals · Debts · Wishlist · Events (Stats hidden until release 3). Month controls only on Budget. CSV/JSON export includes the new kinds and lists.

## 2.4.0 (Dec 5): Treasury, release 1 of `docs/BUDGET-PLAN.md`
- New tab **Treasury** (`state.tr`, section `/* ================= treasury: budget (release 1) ================= */` before settings). Sub-tabs Goals / Debts / Wishlist / Stats are shown but disabled until release 2–3.
- Data: `budgets`, `sections`, `cats`, `wallets`, `tx` (kind `exp` / `inc` / `xfer` / `fx` / `adj`), `months['budgetId|YYYY-MM']` (`over` one-month targets, `rollIn`, `carry`, `closed`, `rollOut`), `rates[day]` cache, `last` (wallet/currency per budget). Money is integer minor units. Each tx keeps its original amount + currency; a converted tx stores `rate:{v,d,src}` (`src:'manual'` when typed). `normTr()` fills defaults; old saves get an empty treasury.
- Rates: National Bank of Ukraine API (has UAH), Frankfurter (ECB) as fallback; on desktop through the existing Rust `fetch_image` (no Rust changes). Offline: nearest known day marked `approx`, replaced when the real day arrives; failures retried after 60 s.
- Quick entry `4500 lunch`, `12€ taxi`, `$9.99 app`, `1 200,50 грн food` (`parseMoney`) → chip in the Purse; no currency = wallet's currency. Drag chip → category row; drag category → chip adds a split part; split amounts / slider in the details panel. Ctrl+K “spend 300 coffee”.
- Details panel (right): expense (amount, currency, date, wallet, rate, split, comment 💬, tags, who paid, receipt photos via paste / drop / pick stored like board images, rich note `data-rich="tx:id"`), income (“don’t count for the tithe”), category (fixed / % of income / this month only, roll-over, its expenses this month), section, wallet (balance, counts, latest movements).
- Wallets: user-made, transfer, exchange (rate from the two typed amounts), count cash → `adj` “Unknown (cash count)” entry + `recon` record.
- Month strip: income − planned = free, spent, left, projected (income − Σ max(target, spent)), per day / week. Zero-based option shows “assign N more”. Per-currency mode (`b.mode='per'`, targets in `cat.perCur`).
- Close month: carry = left − rolled-over amounts → next month’s `carry`; roll-over categories add their unspent part to next month’s target; “Reopen month” takes it back. Export CSV (one row per split part, BOM for Excel) / JSON, month or all.
- Full view like Boards / Atlas: ⛶ button in the Treasury toolbar or Ctrl+Shift+F, Esc returns (same `setFullView`, `canvas-full` class).
- Starts with Bills / Everyday / Giving (Tithe auto 10 %, Charity), all targets 0, wallets Card and Cash.

## 2.3.0 (Dec 3, first Claude Code session)
- **Notes checklists**: Backspace at the start of a checklist line takes the box off (second Backspace joins it to the line above); Delete at the end of a line joins the next one; Ctrl+Shift+9 over several selected lines ticks-boxes them all (or removes the boxes); ticking a box is its own undo step; no stray empty first row.
- **Boards**: a drag that lost its mouse-up (pointercancel, button released outside the window) ends instead of sticking to the cursor; a stale Space (key-up lost) clears after 1.1 s; ideas/notes left editable without a blur become draggable again.
- **High contrast bug found**: the body class `hc` clashed with the habit cell class `.hc` (38 px tall grid, mono font), which squeezed the whole page into the centre. Renamed to `hi-contrast`. Do not reuse short class names on `body`.
- **Project categories** (`state.pcats`, `project.pcat`): Work / Personal / Misc by default; add, rename, recolour, reorder, remove in "Edit categories…" (project ⋯ options or the Time tab). Day report groups by category with subtotals and a summary strip; text/CSV exports include them (CSV: new last column "Category"). Week/Month/Year/All get a category filter and a "By category" list. Everything is computed from the projects on every render, so past reports follow changes at once.
- **Claude access (MCP)**: `src/mcp/taskromancer-mcp.mjs`, a zero-dependency Node MCP server. Reads `data.json` directly; changes go through files: it writes `<data>\mcp\inbox\<id>.json`, the app polls every 1.5 s (`mcpPoll`, only with Settings → Claude access → "Read and change"), runs the op in `tracked` (one undo step) and answers in `mcp\outbox`. Settings → Claude access: Off / Read only (default) / Read and change, "Connect to Claude Desktop" (adds `mcpServers.taskromancer` to `%APPDATA%\Claude\claude_desktop_config.json`), "Copy the command for Claude Code". The app copies the script next to `data.json` on install and on every start after that. No Rust changes were needed (uses `board_dir`, `list_dir`, `read_text`, `write_bytes`). Needs Node.js on the PC. The Microsoft Store build of Claude Desktop keeps its config elsewhere; not handled yet.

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
1. **Board selection bug (reported Nov 27; more fixes in 2.3.0, confirm):** on desktop, left click could not select or drag anything on a board. Could not reproduce in a browser. 2.2.2 added: forget a "stuck" Space after window blur or >1.5 s without key repeat; stop forcing window zoom at 100%. Ask whether it still happens, the Windows display scale, whether the selection frame and right click work.
2. **High contrast layout** (Nov 25): fixed in 2.3.0, real cause was a CSS class clash (see 2.3.0). Likely the same zoom call as above (fixed in 2.2.2 by not touching zoom at 100%). Confirm.
3. **MCP server for Claude**: first version in 2.3.0 (see above). Next: test Jira worklogs through Claude + Atlassian connector. Original plan: a small local server in the app (localhost only, secret key) + an MCP server Claude Desktop / Claude Code starts; tools like "what did I do this week", add quest / note, log time, roll a formula; read-only vs allow-changes switch in Settings; one-click install into Claude Desktop config if possible. Then test logging Jira worklogs through Claude.
4. In-app Jira sync — only if still wanted after 3.
5. **Treasury**: release 2 is in 2.5.0 (with his 3 notes from 2.4.0). Next: he tests it, then release 3 (stats, sync with his wife, achievements) from `docs/BUDGET-PLAN.md`.
6. Smaller ideas not done yet: templates for projects/quests, tags and @mentions in notes, settings search, cleanup of unused board image files, custom unit sprites (PNG with 2 frames, like the tile manager), signed installer (no blue SmartScreen warning).

## Things learned the hard way
- Shortcuts must use the physical key (`keyOf(e)`), the owner often has the Ukrainian layout on.
- Old Windows 10 fonts lack newer emoji (🪙🪵🪦🪓 showed as boxes), avoid emoji newer than Unicode 12 in the UI.
- In WebView2, `pointer capture` retargets dblclick to the stage; use `elementFromPoint`.
- Window commands in Rust must be `async` (deadlock on Windows otherwise); `dragDropEnabled=false` so HTML drag and drop works.
- Undo used to lose unsnapped changes (two notes were lost); that is why every handler is wrapped in `tracked`.

## Owner's own tools
- Aseprite MCP is connected on his computer (working folder `C:\tools\aseprite-mcp`). There is a layered hex tile template `taskromancer_hex_tile_template.aseprite` there (56×88: 16 px overhang, 64 px hex, 8 px cliff; layers: guides, `TILE (export this)` group with cliff, ground, details, tall objects, light). The PNG kit is in `docs/reference/taskromancer-hex-kit.zip`.
