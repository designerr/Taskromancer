# Taskromancer — handoff from the claude.ai chat (Nov 6 – Dec 3, 2026)

Everything was built in one long claude.ai conversation, in Ukrainian. This file carries over what matters. Current version: **2.31.0**.

## 2.31.0 (Jan 1, 2027): counting the wallets, and balances in other currencies

- **Bug fixed:** a wallet took an entry's number as it was, whatever its currency (500 lek paid from a hryvnia card took 500 hryvnias). `walAmt(x,w)` converts: the entry's own rate when the wallet is in the budget's currency, else `rateFor` of its day. The month totals were always right. Wallets counted before this version keep `w.rawTo` (time of their last count): entries older than it stay unconverted, because that count already corrected them. `tr.walCv` marks that the upgrade ran.
- **Count the wallets** (`trCountDlg`, `RC`, `rcCalc`, `rcDraw`, `rcSave`): all wallets at once; empty = skipped. Less in one and more in another of the same currency is offered as a transfer. The rest is split per wallet: categories or the Purse (`exp`), income, `adj` (corrects the wallet only), or the starting balance. In the rows the last one always takes what is left. One undo step. Entries get the last day of a past month, changeable.
- `trKeepCarry`: an entry added this way to a closed month also moves the carried-over amount.
- An old "Unknown" entry has a button that turns it into an expense or income (`tr-adj-turn`).
- `trOpenPrev`: the current month says when the previous one isn't closed, with the amount that isn't counted yet.

## 2.30.0 (Jan 1, 2027): floating dates in the Almanac
- Month and year repeats can fall on a weekday: `rep.on` is `'nth'` (2nd Tuesday) or `'last'` (last Friday); no field = the same date, as before. The weekday and its number are read from `e.date` (`almNthOf`, `almWdOf`), so the editor moves the date instead of storing them twice. Days 29-31 count as "last".
- "Every quarter" in the editor is month with n = 3. The editor lists the next four dates.
- The same rule lives in `taskromancer-mcp-core.mjs` (`evOcc`, `nthDay`): change both. `add_event` / `update_event` take `repeat_on`.
- An older app version on a shared calendar ignores `rep.on` and shows the plain date.

## 2.29.0 (Dec 30): variables in prompts, Esc closes editors
- `{animal}` in a prompt is a variable (`PRV_RE`, `prVars`): letters, digits, spaces, `_ ' -` only, so JSON and `{red|blue}` stay untouched. Names ignore case. An empty value is copied as `{animal}`.
- Copy on such a prompt opens the fill-in dialog (`prFillDlg`); **Roll and copy** on the card does it in one click. Values and sources: `state.ui.pr.vals[id] = { v, s }`, not undo steps; `s` is `''` by hand, `d:deckId` or `f:formulaId`.
- With nothing chosen, `prSrc` finds a deck, a slot label or a formula with the same name (singular/plural too). `prRoll` uses the Randomizer's own rules but its own fresh-draw memory (`prSeen`), so results, history and undo there stay untouched. "Use current roll" takes what the Randomizer shows for slots of the same name.
- Linked deck files are not re-read here; the last loaded tokens are used.
- **Esc saves and closes the open editor** (`escEditor`): quest, project, campaign, habit page, note categories, deck, Treasury and Almanac panels, hex panel. It runs last: menus, pickers and dialogs call `preventDefault` and win. Text typed into an add line but not added yet: the first Esc only leaves the field. Esc now keeps (used to drop) a step's name, a habit number and a board idea's text. Dialogs with a Save button still cancel on Esc, except the prompt editor.

## 2.28.0 (Dec 30): Prompts inside Notes
- **Prompts inside Notes.** A Notes | Prompts switch at the top right of the Notes tab (`state.ui.notesView`); no new tab.
- Data: `state.prompts = { folders:[{id,name,parent}], items:[{id,title,about,text,tool,folder,fav,pics,order,createdAt,updatedAt}] }`, checked by `normPrompts` (missing parents and loops are repaired). View choices live in `state.ui.pr`.
- Pictures are `tr-img:NAME` like note pictures, so Export and cloud copies carry them inside (`imgHolders` / `imgInline` cover them).
- The editor (`prEdit`, draft in `PRD`) saves on any close except Cancel; `prKeep` does it. The dialog's close event can arrive late, so it checks that no newer editor is open.
- Drag: `data-prdrag` / `data-prdrop` with its own `prDrag`, apart from the board's `dragging`. Ctrl+K finds prompts and copies them.
- Idea for later: a negative prompt / settings field.

## 2.27.0 (Dec 28): References as folder cards

- Why: the owner's references are catalogs of series (15 folders with several more in each); a row of folder names took half the screen.
- Browsing and choosing are separate now. Browsing: cards with a cover (the first picture inside), a path, "up", a folder search, and Folders / All pictures (`ui.refs.at`, `deep`). Going up returns to the old scroll position. Choosing what to draw from: + on a card (`ui.refs.pick`, one line `#refBasket`, whole list in a dialog); with nothing chosen it is the open folder. Taking a folder out of a chosen parent keeps its siblings (`refToggle`).
- Keys: `id|` whole added folder, `id|sub` with everything below, `id|sub\.` only the files right in it. `refTree(id)` is the index as a tree, cached on the index.
- Start drawing: Mixed, One from each folder (rounds over the folders), One whole series (a random folder in order, from the first picture not drawn yet). **Draw this folder** (in an open folder) takes just that one, whatever is marked (`REF.only`), in order by default.
- Saved sets: `state.refs.sets [{id,name,pick}]`, undoable. Save set (when something is chosen), a Saved sets list in the same line, Edit sets… to rename and delete. Folders that are not found now stay in the set and are only skipped.

## 2.26.0 (Dec 28): References tab, a gallery of the owner's own folders with timed drawing

- Why: about 77 000 files (205 GB) of references on a slow external drive, mixed with personal photos. So nothing is copied, folders are picked by ticks (none ticked at first) and unticked ones are never entered, the file list is kept so the drive is not walked on every start, and previews are made only for tiles on screen, two at a time.
- The tab is **hidden by default for everyone** (owner's wish): turned on in Settings → Tabs. `normalize` hides it once in older saves (`ui.refsOptIn`); setup presets leave it off.
- State: `state.refs.folders [{id,path,on,off}]` (undoable), `state.ui.refs` (picked folders, order, session settings). In the data folder: `refs/index-<id>.json`, `refs/thumbs/<id>-<hash>.webp`, `refs/seen.json`; `refs` is in `DATA_ITEMS`. The index carries the ticks it was made with (`rule`); when they differ from the state (e.g. after Undo) the folder is read again.
- Rust: `ref_init`, `ref_dirs`, `ref_online`, `ref_index`, `ref_scan` (event `ref-scan`), `save_ref_thumb`, `save_ref_seen`, `ref_forget`, all off the main thread. Previews are drawn in the page (fetch + canvas), so no image crate.
- Session (`REFS`, overlay `#refPlay`): the time of a picture starts when it has loaded; broken files are replaced; an unplugged drive pauses. At the end the time goes to the focus quest or the harvest; the part that ran together with the main timer is not offered again.
- Ideas for next: favourites, hide a picture, warm-ups with different times, a grid over the picture, send to a board, a small always-on-top window.

## 2.25.0 (Dec 21): typing after links, weekends in the Almanac, rate warning, adding time to the right day

- Treasury: the "N amounts wait for an exchange rate" line (`trMissingLine`) now lists those records (income, expenses, savings of the month in another currency without a rate) as buttons; a click (`tr-missfix`) opens the record on the right and puts the caret in its Rate field. Amounts that are not records (category targets, carried amounts) are counted in a note.
- Time log, "Add time to…": frozen projects and frozen quests are left out (`questOptsLive`); the per-entry quest selects still list everything.
- Adding time by hand while the report shows another day asks first (`askDay`): Add to today / Add to <that day> / Cancel. Today: no question.

- Rich text: with the caret at the very end of a web link, typing, Enter, Shift+Enter or a paste went into the link (the new line became a link too). A capture `beforeinput` listener (`linkEndAtCaret`) now moves the caret just past the link first: typed text is inserted after it by hand; for a new line or a paste a zero-width space after the link holds the caret and is removed right after. Typing inside a link still edits the link.
- Almanac: Saturday and Sunday are shaded (`almWe(d)`, `almWeK(k)`, class `we`) in Month (cells and weekday names), Week (columns, all-day row, header) and Year (days and weekday letters). Colours come from theme variables (`--night`, `--stone3`, `--muted`, `--soul`).

## 2.24.0 (Dec 17): quest links show on the Quest Board

- A quest's folders, files and web links now show as small chips under its title on the Quest Board (`qlinks(q)`, same `.plk` look as project links); one click opens it, and it does not focus the quest. A missing file is greyed and struck through. The old single 📎 button is gone (`q-links` action kept, unused).
- Quests (and campaign steps) accept web links: paste `https://…` or `www.…` into the Links box. Stored as `{ id, kind:'web', path:url, label }` (label from `linkGuess`, e.g. ArtStation). `openLink` opens URLs in the browser, `linkMissing` and `revealLink` skip them, the link editor hides Show in folder and Relink for them.

## 2.23.1 (Dec 17): the Hall of Deeds window no longer hangs the app

- 2.23.0 bug: open the hall, maximize it, close it, open it again → the whole app stopped responding (Windows logged AppHangXProcB1: the UI thread waiting on WebView2). The window-state plugin restored the runtime-created `hall` window maximized while it was being made. Now `hall` is on the plugin's denylist and is not restored: it opens 1280×800, centred; it can still be maximized by hand.
- Also: `hall_dir` and `save_hall_image` are async (off the UI thread), and the hall page no longer sends events while it closes.

## 2.23.0 (Dec 17): Hall of Deeds window; deck files can live next to the data

- **Hall of Deeds** (`src/hall.html`, art in `src/hall/`): a CSS-3D gallery walk (no libraries) ported from the prototype in `hall-prototype/` outside the repo. A header button (castle icon, desktop only) opens it as its own window `hall` (`open_hall_window`, normal decorations, size remembered).
  - Data: `state.hall = { halls:[{ id, name, emptyFrame, lines:[], items:[{ id, kind:'image'|'note', file, title, sub, desc, guide, note }] }], current, dir }`, defaults in `normHall` (one empty "Hall of Deeds" for everyone). The main window owns it: the hall window sends `hall-req`, gets `hall-data { hall, stats, data }`, and sends every edit back as `hall-push` (400 ms debounce), which the main window applies inside `tracked('Hall of Deeds')`, so each change is one Undo step; Undo sends `hall-data` back and the hall rebuilds.
  - Live numbers for the guide's `{tokens}` come from `hallStats()` (hours from `q.days`, days, first day, top projects, busiest month, quests done, notes, campaigns, achievements).
  - Pictures are files `hall-<ms>-<n>.<ext>` in the pictures folder: `hall.dir`, or `<data folder>\hall` when empty (`hall_dir`, `save_hall_image` raw body + `dir`/`ext` headers, asset scope allowed at runtime). Edit hall → Pictures folder → Change… moves every `hall-*` file there (`move_hall_images`: copy, check sizes, then delete the originals). Files are never deleted when something leaves the wall, so Undo can bring it back.
  - Save hall to file / Load from file keep the prototype's format `{ app:'hall-of-deeds', version:1, halls, images:{ 'db:img:<key>': dataURL } }`; loading adds a new hall and writes the pictures as files (type sniffed from the bytes). The prototype's export now includes its sample pictures too, so re-save a prototype hall before loading it here. Pictures not in the file show "Picture missing".
  - Dialog boxes are replaced by a second click ("Remove?", "Delete it? Click again").
- **Deck files next to the data**: Settings → Data folder shows how many randomizer deck `.txt` files are outside the data folder; "Copy them here" (`gather_decks`) copies them into `<data folder>\decks` (a missing file is written from the deck's last copy; same name, other text → "name (2).txt"), relinks the decks and, if the scanned decks folder was among them, points it there too. Originals are not touched. One Undo step.
- `move_data` now also carries `hall` and `decks`; after a move, deck paths, the decks folder and a custom hall folder inside the old data folder are rewritten to the new one (`repointPaths`).
- Tested in a fake desktop (hall page with a fake main window: load, import, export, edit, Undo from the main window, two-click delete, folder change; main page: hall data, push and undo, stats, gather decks, move). Rust not compiled locally.

## 2.22.0 (Dec 17): the data folder can move to another drive (MCP core 2.5.0)
- Why: drive C is full; the data folder held ~460 MB (boards 371 MB, backups 88 MB). Next release (Hall of Deeds, prototype in `../hall-prototype`) will add a pictures folder, also not on C.
- `%AppData%\com.taskromancer.app\location.json` = `{ dir, old }`. `dir` empty = data in the app folder (as before). `data_dir()` reads it on every call; a missing folder (unplugged drive) or a damaged location.json is an error, never a silent return to the app folder, which may still hold an old copy.
- Settings → Data folder: path, Open, Move… (`move_data`, async, off the main thread): copies `data.json`, `backups`, `boards`, `mcp` into the picked folder (or `<picked>\Taskromancer Data` when it is not empty), checks every file's size and `data.json` byte for byte, only then writes location.json; on failure removes what it copied and changes nothing. Progress as event `data-move` (percent). Saving waits during the copy (`dataMoving`, then one save into the new folder). Picking the app folder itself moves back.
- The old copy stays until "Delete old copy" (`forget_old_data(keep:false)`: deletes only those four items + `data.json.tmp`, and the folder if then empty; two clicks) or "Keep it" (`keep:true`, just forgets it). A new move is refused while an old copy is pending.
- Board pictures: the asset protocol scope is extended at runtime (`allow_directory(<data>\boards)`) at start and after a move; the static `$APPDATA/boards/**` in tauri.conf.json stays.
- Claude connector: its two script files stay in the app folder (Claude's settings point there); its inbox/outbox move with the data. Core 2.5.0 finds the data through location.json on every call (next to itself, then in %AppData%), before the old "data.json next to me" rule, so a move made while Claude runs is followed at once.
- Not moved: WebView2's own folder (`%LocalAppData%\com.taskromancer.app\EBWebView`, ~100 MB; it holds the localStorage copy). Possible later.
- Tests: fake-desktop copy of the page (scratchpad `trtest/fake.js`): move with progress, no save during the copy and the next save into the new folder, failed move changes nothing, delete old copy (two clicks), connector paths. Connector: a node test with an old data.json next to the core and location.json pointing elsewhere reads the new place. The Rust side was not compiled locally (no Rust toolchain on this computer).

## 2.21.1 (Dec 15): Week plan leaves out chosen categories; 24-hour time fields
- `state.wpSkip` (project category ids, '' = no category; default `['personal']`, also for old saves): their projects do not show in "Outside the plan" or its totals; a project you plan always counts. Chips "Count time of …" under the week plan (`wp-cat`, undoable) + "Edit categories…". MCP core 2.4.1: `week_plan` applies it and lists `not_counted_categories`.
- The browser's `<input type="time">` follows Windows and showed AM/PM. Replaced by `clockField()` text fields (Time tab "Add time" start, treasury reminder time) read by `parseClock()`: 14:30, 1430, 930, 9, 9.05, 21-45, 9:30pm → "HH:MM"; tidied on change.
- Tests: scratchpad `t/wp2.js`.

## 2.21.0 (Dec 14): Week plan on top of Campaigns
- Why: work is planned per week in a spreadsheet (4h / 8h blocks per project), then managers' asks and old projects eat the time. The owner wants to see planned vs given per project for the week, separate from quest estimates.
- `state.wplan = { monday: { projectId: minutes } }` (normalize cleans bad weeks/values; every week keeps its own plan). Panel `wpPanel()` at the top of Campaigns: week arrows (`ui.wpOff`), fold (`ui.wpOpen`), per project: hours field (`data-wp`, parseDur), −4h/+4h/+8h, bar spent/plan with an even-pace mark (Mon–Fri, by end of today, current week only), "left / not used / over". "Outside the plan": projects with time that week but no plan. Add a project (`data-wpadd`, starts at 8h), Copy last week's plan, Copy report (`wpReport`). Harvested time of that week not given to quests is shown as a hint (it is not counted until given).
- Spent = sum of `q.days` of the project's quests in Mon–Sun, so it moves the moment harvest is allocated. Over-plan uses the amber `--near` colour, not red.
- MCP core 2.4.0: `week_plan` (read) and `set_week_plan` (op; hours as number or "12h30m", 0 removes, `replace`).
- Tests: scratchpad `t/wp.js`.

## 2.20.2 (Dec 13): Connector: a new deck never overwrites a similar one
- `mcpFindDeck(ref, exact)`: `update_deck` with `create: true` now matches only an id or the whole name, so creating "D&D: Encounter: City" no longer edits "D&D: Encounter: City at night" (it did: the lookup also took any deck whose name contained the text).
- Without `exact`, a part of a name still works but only when it fits one deck; several matches give an error listing them (protects `delete_deck`, `add_to_formula`, slots too).
- Content (via MCP, in the owner's data, not in the repo): One-Shot rebuilt on the three-act structure + Harmon's story circle; ~25 new D&D decks distilled from the owner's PDF archive; new formula D&D · Journey Day.
- Tests: scratchpad `t/dk.js`.

## 2.20.1 (Dec 13): Randomizer: look up pictures of a token
- 🔍 on every token (`tok-search`) opens a picture search for it in the browser (`openWeb`); Shift+click adds the deck name without a pack prefix (`deckHint`: "D&D: Props" -> "Props"). 🔍 next to the brief (`brief-search`) searches the whole brief (lines joined with ", ").
- Where to search: `rnd.search` = gimg (Google Images, default) / pin (Pinterest) / wiki (Wikipedia) / art (ArtStation), select in the randomizer settings row (`data-rnd-search`, `SEARCH_SITES`, `searchUrl`). Searches use the original token text, not the translation.
- Tests: scratchpad `t/sr.js`.

## 2.20.0 (Dec 13): Randomizer translations (Google Translate)
- Button **文A** in the randomizer toolbar (`tr-tog`) shows a translation under every token and every brief line; language select EN / UA / RU (`data-rnd-trlang`). Only the randomizer: notes are never sent anywhere.
- `rnd.tr { on, lang, mem: { lang: { text: { t, own? } } } }`. `trFill()` runs after `renderAll()` on the randomizer tab and asks only for texts not in `mem` (free `translate.googleapis.com/translate_a/single?client=gtx` endpoint, lines joined with \n, chunks of ~1500 chars; CORS allows it, CSP is null). Same-as-source translations are hidden. Up to 3000 remembered per language; own ones are never dropped.
- Click a translation (`tr-edit` → `trEdit`) to fix it: Save (own: true, shown in the accent colour, Google is not asked again), Ask Google again, open in Google Translate, empty = no translation. Each is one undo step.
- If Google does not answer: one toast, `trFailed` stops further asks until 文A is pressed again or the language changes; own translations still show.
- Tests: scratchpad `t/tr.js` (11 checks, real requests).

## 2.19.1 (Dec 13): Notes: the ··· menu stays inside narrow cards
- `.note-head`: the category select and the date can shrink (`flex:0 1 auto`, `min-width`, date ellipsis); the grip, pin and ··· buttons never shrink. Before, in narrow cards the ··· button was pushed out under the next card.

## 2.19.0 (Dec 13): Randomizer: groups, choosing tokens, linked slots, cards, dice, add-ons (MCP core 2.3.0)
- **Groups**: `formula.group`, `deck.group` (free text, datalist). Group bar over the formula chips (`fGroups`, `state.ui.fGroup`, '~' = no group) and over the library (`dGroups`, `dGroupBar`, `state.ui.dGroup`); formula search `state.ui.fQ` when there are more than 10. Slot deck select uses optgroups. Daily settings get "Whole groups" chips (`daily-g` turns daily on/off for every formula of the group).
- **Choose a token yourself**: ▾ on a token (or in the slot head) opens `.tpick` (`tpOpen`/`tpFill`/`tpApply`, `TP`): search the deck or type your own text. The pick is locked (also in `slot.locks`), then `rerollDependents`. One undo step ("Choose a token").
- **Linked slots**: `{=Label}` in a deck line is replaced by what the slot with that label got in the same roll (`SLOTREF_RE`, `ctxFrom`, `curCtx`). `{A|B}` = deck A, else deck B (`refValue`). So `{Names: {=Race}|Names: Any}`. Rolls go in dependency order (`slotNeeds`, `orderByNeeds`); rerolling/choosing/Never on a slot rerolls the unlocked tokens of slots that use it.
- **Dice and numbers in tokens**: `{3d6}`, `{d20+2}`, `{4d6kh3}`, `{18-60}` (`DICE_RE`, `RANGE_RE`, `diceValue`, `rollTerm`). Rolled once with the token (templates do not roll dice; put them in a deck line).
- **Cards**: a template with several lines gives a multi-line brief; a line whose places are all empty is dropped (`briefFrom(f, results, extra)`). Brief / daily text use `white-space:pre-line`; Save to notes keeps the lines; the top line and the daily journal join them with " · ".
- **Add-ons (modules)**: `f.module` (+ `f.modFor` = group offering it, '' = all) ; a formula keeps switched-on add-ons in `f.mods`. Chips "Add-ons" under the Roll row (`modRow`, `mod-tog`), add-on tokens under a "+ Name" header (`modHeadHtml`). `curSlots()` = the formula's slots + its add-ons' slots, so rolling, locks, picks, rerolls work for them; `briefAll(f, results)` = own brief + one per add-on (add-on templates and decks can use the formula's slots). Add-ons are never daily prompts themselves; the daily prompt of a formula includes its add-ons (`rollFormulaAlone`).
- **Dice tab** (third tab of the left panel, `dicePanel`): click dice into a pool (Shift+click removes), bonus, Normal / Advantage / Disadvantage (each single d20 rolled twice), or type a formula (`parseDice`, `rollDiceExpr`: `2d6 + 1d20 + 3`, `4d6kh3`, `2d20kl1`). Result: total, every die (highest face green, ones red, dropped struck), natural 20 / 1, copy; earlier rolls re-roll on click. Stored in `rnd.dice { pool, mod, expr, adv, hist[30] }`.
- MCP: `roll` gets `pick` ({"Race":"Dwarf"}) and `modules`; output brief is the full card with add-ons. `new_formula` / new `update_formula`: group, emoji, template, daily, module, module_for, modules, slots [{deck, amount, label}], add_slots, remove_slots. `update_deck`: group. `randomizer` read: groups, add-on info, syntax help. New `roll_dice` (worked out in the core, no app needed; times, advantage).
- Tests: scratchpad `t/rn3.js` (33 checks).

## 2.18.1 (Dec 13): one way to store deck tokens (MCP core 2.2.1)
- A token is shown exactly as stored: `tokText` no longer turns every dash into a space.
- Once, on load (`migrateDash`, `rnd.fmt = 2`): decks written dash-for-space (`isKebab`: almost no token has a space, at least 15% have a dash) get `dekebab` (dashes in tokens without spaces become spaces; digit-digit dashes and `{Deck}` names stay) and `deck.dash = true`. Their marks (`w`), fresh draws (`seen`), slot locks, current results, history, kept combinations and daily variants are remapped. Real save check: dash decks look exactly as before; real dashes elsewhere (royal-blue, anti-gravity, хмарками-шиншилами) now show.
- Text -> tokens: one token per line. `isCommaList` (every line has commas, pieces short: max 8 words, average 4 or less) splits at commas instead; all Token Vault files are comma lists and are read right. `readDeckText(text, d)` is used for every file read (import, reload, folder scan, linked refresh): parse + dash fix for `d.dash` decks (or new dash-style files). Files on disk are never changed; Save as .txt writes one token per line.
- Deck editor: always one per line; pasting a comma list turns it into lines. The 2.18.0 "One token per line" box is gone (`deck.lines` still honoured if set). MCP `update_deck`: each array element is one item, `one_per_line` dropped.
- Tests: scratchpad `t/rn2.js` (rules + migration + the real save), `t/vault.js` (every Token Vault file).

## 2.18.0 (Dec 13): Randomizer: fresh draws, More often / Never, decks inside tokens (MCP core 2.2.0)
- **Fresh draws** (`rnd.fresh`, default on, "Fresh draws" box under the mix): a bag per deck, `rnd.seen[deckId] = {token lowercased: times drawn}`. A token waits until the rest of the deck had its turn (a favoured one gets 2 turns per round); when all are used up the round starts over. `drawOrder(v)` orders tokens (fresh first, weighted random), `markSeen`. Emoji slots use key `e:<slotId>`. Deck editor shows "N of M not drawn yet this round" + Start over (`deck-fresh`).
- **More often / Never** (`rnd.weights`, default on, "★ More often / ⊘ Never" box): `deck.w = {token lowercased: 2 | 0}`. ★ and ⊘ buttons on deck tokens (`tok-more`, `tok-never`; Never also rerolls that token and drops its lock). Deck editor lists the marks as chips (`deck-w` takes a mark off); card meta shows ★n ⊘n. With the box off marks are kept but ignored.
- **Decks inside tokens**: `{Deck name}` (case-insensitive) is replaced by a token of that deck, `(a|b|c)` by one choice; nested up to 6 levels, loops stop; an unknown name stays as written and the editor warns. `expandTok`, `REF_RE`, `CHOICE_RE`, `deckByName`, `deckRefs`, `unknownRefs`. A rolled token keeps `src` (the deck line) next to `t` (the text shown); ★/⊘ act on `src`. Inner picks count as fresh draws; the same inner token is not used twice in one phrase. Renaming a deck rewrites `{Old}` in other decks (`renameRefs`, on change, `deckNameWas` from focusin). Card says "inside <deck>" when only other decks use it. Linked-file refresh also refreshes decks used inside tokens.
- **One token per line** (`deck.lines`, `deck-lines`): commas stay inside tokens; `parseTokens(text, lines)` at every import / reload / rescan / MCP. Turning it off splits existing tokens at commas (undoable).
- `pickToken` now returns `{t, src}`; callers use `tokOf(c)`.
- MCP: `randomizer` read shows settings, syntax, per deck `one_per_line`, `more_often`, `never`, `uses_decks`; `update_deck` gets `one_per_line`, `more_often`, `never`, `normal` and renames update references; `roll` takes `text` (+ `times`) to try a phrase without changing anything; new `randomizer_settings` (fresh_draws, more_often_never, no_shared_words, start_over deck or "all").
- Tests: scratchpad `t/rn.js` (36 checks).

## 2.17.0 (Dec 13): Mood tracker in Habits (part 1)
- Inspired by the paper "Mood tracker" sheet the owner's wife fills in. Starts empty: only the 11 mood categories are pre-filled (her sheet's legend), no days are imported.
- Data: `state.mood = { cats:[{ id, name, color, emoji }], days:{ 'YYYY-MM-DD':{ p:[{ c, v }], note } }, months:{ 'YYYY-MM': note } }`, defaults and clean-up in `normMood()` (called from `normalize`). Old saves get the defaults.
  - Coloured moods share the day in whole percents (sum 100, `mdFix`). A mood with no colour (🎯 Present, ✋ Cautionary) is a mark on top with `v:0`, like the dot and cross on paper; it takes no share.
- Habits tab, top: Mood box for the selected day (arrows / Today). Click a mood = the day is that mood (again = clear); Shift/Ctrl+click or dragging a chip onto any day mixes it in. Mixed day: bar with draggable dividers (Shift snaps to 5%) and % fields. Optional one-line note.
- Below the habits: Mood calendar (Year in pixels, 12×31 like the sheet, diagonal bands for mixed days, marks as emoji; Month view in Almanac style with an end-of-month "patterns?" note) and Mood over time (Week/Month/Year/All columns with percents, a total strip, list by mood, mark day counts). Side by side from 1280 px.
- "Moods…" dialog: rename, colour or "no colour", emoji, reorder, add, delete (days drop it and re-share; undoable).
- Emoji picker has a 🎭 tab with the mood emojis, and search finds them by mood name, so they can go into any text.
- Scales 1–5 (`state.mood.scales`: id, name, emoji, color, lo/hi words, `hours`, `hidden`; defaults ⚡ Energy and 🌙 Sleep with hours). Per day `days[d].s = { id: 1..5 }`, `days[d].hr = { id: hours }`. Pips in the day box (click the same pip again to clear), hours field for Sleep. Edited in "Moods…" (add, rename, colour, what 1/5 mean, hours, hide, delete).
- Day note is rich text (`days[d].html`, editor key `md:<day>` in `richChanged`, same toolbar as Notes, so mood emojis via 🎭). "📝 Add note" opens it; "Delete note" is undoable. It is NOT a note in the Notes tab (private, on purpose). A plain `note` from a pre-release build is turned into `html` by `normMood`.
- Hover card (`#mdTip`, `mdTipCard`) on any day cell or day column after 350 ms: date, mood mix bar, marks, scales, sleep hours, note text (10 lines max). Days with a note get a folded corner.
- Calendar has a Mood / ⚡ Energy / 🌙 Sleep switch (a scale shows as shades of its colour, number in the cell); the Month view shows thin scale bars under each mood day. Mood over time adds average cards per scale and lines/dots of the average (1 at the bottom, 5 at the top).
- Not in MCP on purpose (private). Possible next: "what lifts the mood" hints from habits and tracked time, evening reminder, colour of the day in the Almanac, an opt-in Claude switch. The owner asked for no "Mood journal" list and no mood notes in the Notes tab.

## 2.16.1 (Dec 12): the Claude connector picks up app updates without restarting Claude
- Claude Desktop keeps the connector process running, so after 2.16.0 it still used the old code (notes cut at 2000 characters, no read_note) until Claude was fully quit.
- The connector is now two files in `%AppData%\com.taskromancer.app`: `taskromancer-mcp.mjs` (small, only the MCP protocol; this is what Claude starts) and `taskromancer-mcp-core.mjs` (all tools, `export`s `TOOLS`, `callTool`, `listTools`, `VERSION` 2.1.0, `INSTRUCTIONS`).
  - The loader re-imports the core when its file changes (checked on every request, plus `fs.watchFile` every 3 s; the import URL carries `?v=<mtime-size>`) and sends `notifications/tools/list_changed` (capability `tools.listChanged`). A broken or half-written core keeps the old tools.
  - `mcpInstallScript` writes both files, and only when their text differs (so a normal start doesn't trigger a reload).
- The first switch still needs one full restart of Claude, because the running process is the old single-file server.

## 2.16.0 (Dec 12): Claude connector, part 1 of "everything through MCP" (MCP server 2.0.0, 42 tools)
The owner asked for the whole app to be usable through MCP. Agreed plan: in parts, one release each; deleting allowed (each change is one undo step).
- **Part 1 (this release): quests, projects, campaigns, notes, timer and sessions, calendar, randomizer.** Next parts: Treasury (budget); Habits; Boards, Atlas, quotes.
- Reads are done by the script from data.json (works with the app closed): `get_quest`, `list_campaigns`, `note_categories`, `list_events` (repeats expanded with a copy of `almOcc`), `calendar_categories`, `randomizer`; `list_projects` takes `project` and shows links; `timer_status` lists harvested parts (chunk ids) and the session.
- Changes go through the app (`MCP_OPS`, `tracked`, one undo step each): `update_quest`, `add_objective`, `delete_quest`, `set_focus`, `add_project`, `update_project`, `delete_project`, `add_campaign`, `update_campaign`, `delete_campaign`, `update_note` (full text / append / prepend / `replace` inside the html keeping formatting, pictures and links / category / pin / link-unlink), `delete_note`, `timer`, `give_time`, `discard_time`, `session`, `add_event`, `update_event`, `delete_event`, `roll`, `update_deck`, `delete_deck`, `new_formula`, `add_to_formula`. `add_note` takes `pinned` and `link`.
- The names given by Claude are matched like in the app: id, then exact name, then part of the name.
- The Settings text under "Claude access" was updated.

## 2.15.1 (Dec 12, released with 2.16.0): Claude connector reads whole notes (MCP server 1.1.0)
- `search_notes` used to return only the first 2000 characters of each note, and there was no way to read the rest. Now:
  - New `read_note` (id or words from the title): the full text, links from the note (address + link text, no pictures or data: URLs), linked projects / campaigns, category, dates, number of pictures. Notes over `max_chars` (default 100 000) come in parts via `offset` / `next_offset`.
  - `search_notes`: every word of the query must appear; filters `category` and `linked` (project or campaign); gives title, length, linked and a 600-character preview (around the first match), pinned first.
- The app rewrites `%AppData%\com.taskromancer.app\taskromancer-mcp.mjs` on start (when the connector was set up), so updating the app is enough. Claude Desktop / Claude Code must be restarted to see the new tool.

## 2.15.0 (Dec 11): category currency, mini timer freeze, smoother scene
- **Mini timer from the tray froze the whole app** (Windows "not responding"). Building a window inside the tray menu handler deadlocks on Windows (wry#583). The handler now spawns `open_mini_window` on `tauri::async_runtime`. The button path was already an async command.
- **Treasury: a category can have its own currency** (`cat.cur`, '' or missing = the budget's main currency; never set for the tithe; not added by `normTr`, so shared budgets don't see every category as changed).
  - Main mode: `monthCalc` gives `Tc` / `Sc` (target / spent in the category's currency) and `curOf`. Expenses in other currencies are counted at their day's rate. `T` / `spentBy` stay in the main currency for every budget sum. A % target, roll-in and "this month only" are shown in the category currency (the override is stored in it).
  - Changing the currency converts a fixed target at today's rate when one is known.
  - Category panel: Currency select and "Add an expense here" (`tr-cat-spend`): the expense goes straight into the category, in its currency unless another is typed. `trAddExpense` takes an optional `defCur`. A small currency mark is shown next to the category name.
- **Smoother scene, Settings > Scene motion**:
- 10 frames a second (2.13.0) looked choppy. New setting `ui.sceneFps`: Smooth 60 / Balanced 30 (default) / Light 10 (`sceneFps()`, `acc-fps`).
- The scene clock now runs on `requestAnimationFrame` (follows the screen refresh), skipping frames to keep `SCENE_FPS`. While the app is in the background it idles at 4 checks a second.
- Measured CPU of one core, scene moving: Chin 11 / 17 / 29%, Vinyl 12 / 23 / 38%, Aqua 13 / 26 / 53% at 10 / 30 / 60.

## 2.14.2 (Dec 11): nearer rows always in front
- In 2.14.1 a minion was a single element for all its lanes, so the drawing order depended on the minion, not the row: a chinchilla on the top row could cover one on the bottom row.
- Now every theme uses one element per lane (`data-leg="k/L"`), and the lane layers are drawn back to front by `y` (with `th.mid`, Quarry keeps its lane order around the pile).
- The scene clock skips copies on another lane: each entry keeps its own time (`scKeep` WeakMap, survives the 3-second refresh) and writes `currentTime` only while its lane is active (plus one last write when it leaves). Bobbing inside a hidden copy is not advanced. The CPU cost is the same as 2.14.1 or lower.

## 2.14.1 (Dec 11): minions do round trips over all lanes (`circuitSvg`, next to `minionsSvg`)
- Themes with 2+ straight lanes (all but Aqua and Bees) no longer have separate groups per lane. Each minion runs lane 1, then lane 2, … and back.
  - Chinchillas: top row to the left, then bottom row to the right. Vinyl notes: a different staff line each pass. Neon, Derby, Necro, Alien: through all rows.
  - Keyframes are generated per theme into a `<style>` inside the scene (`cl<theme>a`, or `cl<theme><k>` per lane). Lap = leg duration × number of lanes. The direction flip is part of the keyframe transform; fade in / out at each lane end, as before.
- If the same picture is used on every lane (skins via a picker function, or the same sprite) and there is no `th.mid`, it is a single element per minion (as cheap as before).
- Pirate (carrier → sailor) and Quarry (empty → full truck, the pile `mid` in between) keep one element per lane in its own layer, synchronised by the same duration / delay, so the sprite changes and the pile stays in front or behind correctly.

## 2.14.0 (Dec 11): lighter on the computer, part 3 of 3: note pictures as files (section `note pictures as files` before `scene clock`)
- On desktop, pictures inside notes, quest notes and Almanac event descriptions are stored as files in `%AppData%\com.taskromancer.app\boards` (same folder and `save_board_image` / `read_board_image` / asset protocol as board images).
  - Saved html: `<img src="tr-img:NAME">`. `sanitize()` turns it into the asset URL with `data-img="NAME"`; `richChanged` turns it back with `imgStore()`.
  - `imgExternalize()` moves any `data:image` it finds. It is triggered from `deskSave` whenever the saved text contains `data:image` (paste, import, restoring an old copy) and also updates open editors.
  - The first time, it writes `backups\before-note-pictures-<day>.json` (localStorage flag `tr-img-moved`). Files are never deleted. `imgKnown` reuses file names, so restoring an old copy makes no duplicates.
  - Copies that leave the computer get the pictures back inside: `doExport` and `cloudBackup` go through `imgInline()`. The hourly / daily backups in AppData keep the references (same machine).
  - The web version is unchanged (pictures stay inside the data).
- The owner's data: 1.8 MB → 447 KB; click ~31 → ~27–35 ms (noise), undo memory 13.6 → 3.6 MB for 8 steps.

## 2.13.0 (Dec 11): lighter on the computer, part 2 of 3: scene clock (section `scene clock` before `tick`)
- The cost was not the number of SVG shapes (turning the still parts into pictures saved only ~20%). The cost was that CSS animations redraw the scene at the screen's 60 fps.
- Now the scene's looping CSS animations are paused through the Web Animations API and moved by hand 10 times a second (`SCENE_FPS`):
  - `sceneRefresh()` collects `#sceneSvg.getAnimations({subtree:true})` (infinite ones only). It runs when `scDirty` is set (scene class change, background, calm, rebuild) and every 3 s.
  - What should move is still decided by CSS: `cssWantsRun` reads the computed `animation-play-state`.
  - Do NOT call `document.getAnimations()` or `getAnimations()` on every tick: it flushes style and costs more than it saves.
- Loop lanes (Aqua fish, Bees) no longer use SMIL (`animateMotion` / `animate`). The `[data-lp]` groups are placed along the path by `placeLoop` with `getPointAtLength`; the facing flips at the half-way point as before. SMIL `setCurrentTime` was very expensive, so avoid it.
- Measured with the scene moving, all 10 themes: 28–42% → 6–13% of one core. With the app in the background it is still ~1.4% (2.12.0).

## 2.12.0 (Dec 11): lighter on the computer, part 1 of 3
Measured on the owner's real data (1.8 MB, of which 1.4 MB are pictures inside notes) in Edge (same engine as WebView2):
- The pixel scene's looping CSS animations cost ~30% of one CPU core whenever the window is visible (march + bob nested transforms repaint the 1400-node SVG every frame). Stepping the timing or own layers did not help much.
  - New: `bgStill()` puts `body.bg-still` on while the window is not active (blur / hidden) and pauses the looping animations (scene, focus glow, flame marks, live dots, atlas hero). Measured: 28% → 1.4%.
  - Setting "Pause animations while I work in other apps", on by default (`ui.animAlways` = keep moving). Toasts and other one-off animations still play.
- Each click packed the whole data ~5 times. Now:
  - `coreJSON()` (state without ui / timer / sess.run / updatedAt / dayTimed) is packed once before and once after, and that same text is the undo copy. `restoreFrom` also keeps `dayTimed`.
  - On desktop, the localStorage copy is written together with data.json (debounced, the same text), not on every click. `deskLoaded` is now `var` because `save()` reads it early.
  - Measured: click 80 → 31 ms, focusing a field 24 → 11 ms.
- Undo history is capped at ~30 MB of text (was 80 MB), 5–40 steps.
- Next: release 2 = scene drawn as a small pixel canvas at ~8 fps (cheap even while it moves); release 3 = note pictures into files (data 1.8 → ~0.4 MB).

## 2.11.0 (Dec 11): campaigns get categories and links, notes link to projects and campaigns (section `linked notes` after `project links`)
- `LO(id)` = project or campaign; the whole links code (chips, editor, pickers, reorder, drop a URL, Ctrl+K) now works for both.
- Campaigns: `g.pcat` (same categories as projects), `g.links`. Category badge on the bar, links + 📝 row under the bar (`glinksRow`), picker / links / notes in the open panel, category filter (`ui.goalCat`, `goalCatChips`) and a "By category" sort.
- Notes: `n.refs = [project or campaign ids]` (one note can belong to several).
  - Note card: chips of its projects / campaigns (click → go there); menu item "Link to project / campaign…" opens a checkbox dialog (`nrefDlg`).
  - Project / campaign: `ownerNotes(o)` lists linked notes as editable rich boxes, with ↗ (show in Notes), × (unlink, the note stays), "New note" and "Attach an existing note…".
  - Project header 📝N chip opens a notes drawer (`ui.pNotes`); in edit mode the notes are in the options panel instead (never both, so one editor per note).
  - Notes search also matches the names of linked projects / campaigns. Duplicate copies `refs` as a new array.

## 2.10.0 (Dec 11): project links, quest line on demand (section `project links` just before `tick`)
- Project links `p.links = [{id, e, t, u}]` (normalized in `normalize`):
  - Chips in the project header next to the name, visible when collapsed too. `fitLinks()` hides the chips that don't fit (runs after `renderBoard` on the board tab and on resize); the hidden ones go into a "+N" menu (`plkMenu`).
  - Open: `openPLink` → `openLink` for paths (folder / file), `openWeb` for URLs. `plkNorm` adds https:// to bare domains.
  - Editor in the project options (`plinksEditor`, fields `data-plf` → `plkChange`):
    - drag ⠿ to reorder (pointer-based, one undo step), × to delete;
    - the add form guesses emoji + label from the address (`LINK_GUESS`, `linkGuess`);
    - 📂 Folder… / 📄 File… pickers (`plk-pick`, desktop only).
  - Dropping a URL from the browser onto a project header adds it. Ctrl+K finds links by project + label words ("shaw figma").
- The "New quest…" line no longer sits under every project:
  - The `+` button in the header (`p-qadd`, `ui.qAdd`) opens it **above** the quests. It also shows in edit mode and in empty projects.
  - Enter keeps it open for the next quest; Esc or leaving it empty closes it.
- Fixed: the quest tooltip showed `${T.crypt}` literally (nested template inside a string).

## 2.9.0 (Dec 9): Almanac, owner's notes on 2.8.0 (week and year views, 24-hour time, calendars shared with anyone)
- Week view (`almWeek`):
  - 15-minute grid, 48px an hour (`AL_PPM`), "all day" row on top, red now-line. Overlapping events sit side by side.
  - One `pointerdown` handler on `#alkCols`: drag on empty space = new event, drag an event = move it, drag `.alk-rs` = resize. Each is one undo step.
  - Moving a repeating event shifts the whole series. Scroll position is kept (`alWkScroll`, `almAfterRender`, called from `renderBoard`).
- Year view (`almYear`): 12 mini months. A day with events is tinted with the first event's colour; a dot means more than one. Clicking a month name opens it.
- Navigation per view: `'al-m'`, `almWeekTitle`, `almViewHtml`.
- Time format:
  - `ui.h12`, default 24-hour; `fmtT()` sits next to `fmtTime`, which now uses it everywhere.
  - The event time is a text field parsed by `parseTimeIn` ("9", "930", "21.30", "9:30pm"), because `<input type=time>` follows the Windows locale and showed AM/PM.
- Calendars (`state.alm.cals`):
  - An event's `cal` ('' = private) and `addedBy {dev, name}`.
  - Sharing is per calendar, separate from the budget: `ALS()` = `state.ui.alSync.cals[cid] = {dir, known, peers, last, err}`.
  - Each computer writes `taskromancer-cal-<cid>-<device>.json`, using the same newest-wins + tombstone scheme as the budget (`alScan` / `alMerge` / `alPut` / `alReapply` on undo). One folder can hold several calendars.
  - Uses the same name (`TRS().name`) and device id as budget sharing.
  - "Remove from this computer" forgets the sync first, so the others keep it.
  - Toolbar chips show or hide each calendar (`ui.alm.hide`).
  - The week strip filter: my private / shared added by me / shared added by others (`almWho`).

## 2.8.0 (Dec 9): Almanac, release 1 (section `almanac` just before `tick`; plan in `docs/ALMANAC-PLAN.md`) + owner's notes on 2.7.0
- New tab **Almanac**, data in `state.alm = { events, cats }` (`almDefaults`, `normAlm`, `almNormEv`), view state in `state.ui.alm` (`ALU()`).
  - Repeats: `almOcc(e, from, to)` returns occurrence start days; it jumps ahead for old repeating events and clamps the 31st / Feb 29. `almSpan` gives multi-day length; `almNext`, `almCount` (days until / since).
  - `almItems(from, to, who)` merges events with read-only layers: campaign deadlines, open debt due dates, regular payments. Clicking a layer opens it in its own tab (`almGo`).
  - Views: month grid (double-click a day = new event), list (30 days / 3 months / year), side panel with the day, counters and the editor (`almEditor`, fields `data-alf` → `almChange`, description `richBox('ev:'+id)`).
  - A new event left untouched is dropped (`almDropEmpty`). Categories dialog: `almCatsDlg`.
  - Top line: events with `ahead` days show in `#almAhead`, max 2, then +N.
  - Week strip `#almWeek` at the bottom of the left column: next 7 days from today, max 2 emoji per day + "+N". Clicking an emoji opens the event, clicking the day opens the day.
  - Settings → Almanac: week start (`ui.weekStart`, also used by the Habits calendar via `weekStartOf`), strip on/off (`ui.almWidget`), strip filter Mine / Partner's / Shared (`ui.almWidgetWho`; layers count as mine).
- Fixes from the owner's notes on 2.7.0:
- Dialog backdrop closes only when the press *started* outside too (`dlgDownOut`), so drag-selecting text out of a dialog no longer closes it.
- Old fixed emoji rows (quest/project `EMO`, category `CAT_EMOJI`, hex icons) now show recent picks first (`emoQuick`) plus a `⋯` button (`emo-more`) that opens the full filtered picker; 🏃 removed from the starter row.
- Board note cards follow the note's width in Notes (`noteCardSpan`, `it.span`; own resizing kept in proportion), applied on every `syncBoard`.
- Scene skins (cars, chinchillas, fish, notes, hovercars): `minionsSvg` picks skins from a day-seeded random, same all day, new line-up each day; `tick` rebuilds the scene after midnight (`sceneDay`).

## 2.7.0 (Dec 6): emoji picker (section `emoji picker` just before `tick`)
- `EMOJI_CATS`: 1150 emoji from the Unicode **emoji-test.txt 12.0** (what Windows 10 shows), fully-qualified only, in 8 groups: Smileys, Hands & Body, Animals & Nature, Food & Drink, Activity, Travel & Places, Objects, Symbols. Left out on the owner's request: people, skin tones, flags, religious places and symbols, gender signs, zodiac; also 🖕. `EMO_KEYS` adds everyday search words (☕ = coffee, ❤️ = love, 👍 = yes…), names are English (CLDR).
- One picker (`emoOpen`, `#emoPick`, fixed position, put inside an open dialog so it is clickable): search, group tabs, recently used (`ui.emoRecent`, 32). Any `input[data-emo]` (every icon field: quests, projects, project categories, Treasury budget/section/category/wallet/goal/regular payment/event, habits, atlas regions, formulas) opens it on click and still accepts typing. **Ctrl+;** (physical key, `e.code==='Semicolon'`, only inside the app and only in a text field) opens it in any input, textarea or rich text (notes, board text) and inserts at the caret; 😀 button in the rich-text toolbar. Esc closes only the picker.
- Randomizer: “+ Emoji” slot in a formula (`kind:'emo'`, `cat` = group or all, amount = how many), rolls like a deck, bigger tokens.

## 2.6.1 (Dec 6): phrases
- Built-in phrase lists of themes added after someone's first run were missing (normalize only seeded lists when there were none). Now every missing built-in list (`q-*`) is added on load unless the owner deleted it (`quotes.removed`; “Restore built-in lists” clears it).
- “Show phrases from” has **All phrases from every list** (`quotes.active='all'`).
- Fixed: “Delete list” in Phrases never worked, its action name `q-del` clashed with deleting a quest; now `ql-del`.

## 2.6.0 (Dec 5): Treasury, release 3 (section `treasury: release 3` just before `tick`) + owner's notes on 2.5.0
- **Owner's notes on 2.5.0**: category **bar colour** like Campaigns (QCOL swatches + “no colour” = green / yellow / red; `.tr-bar.own` uses `--bc`, over the target adds a red end cap). **Split bar** rebuilt like Harvested time: coloured parts with draggable dividers (`trSplitBar`, `trMoveDiv`), steps of 5 (1 for amounts under 20; Shift = 1, Alt = cents), arrow keys on a focused divider, unsorted rest shown hatched, exact amounts still typed below, “Split evenly” (`trEven` rounds to 5). One undo step per drag. **Wishlist ★1–5** (old 1/2/3 mapped to 1/3/5 once, flag `w.p5`).
- **Stats** sub-tab (`viewTrStats`): Week / Month / Year / All with arrows; cards (spent vs plan, income, put aside, per day, vs previous period); bars by section per day or month with the plan as a dashed line (per-day allowance in Month, monthly plan in Year/All, never before the budget's first entry); by section spent / plan (click = every category of it); top categories with Δ vs previous period; who paid (if more than one); heatmap of spending days for 12 months. Click a day → its expenses in the details panel; click a month bar → that month. Per-currency budgets get a currency switch.
- **Sharing a budget** (desktop): Budget settings → “Share with family” (your name + pick a cloud folder); the other computer: budget list → “Join a shared budget…”. Each computer writes only `taskromancer-sync-<device>.json` (device id in localStorage) into the folder and reads the others every 20 s / on focus / before quit. Every record of the shared budget (budget, sections, categories, wallets, entries, goals, debts, wishes, regular payments, events, month records) has a version (time + device); the newer wins, deletions are tombstones; local changes are found by hashing records against `ui.trSync.known` (no need to touch every edit). Undo/redo re-applies records last written by the other computer (`trSyncReapply`, so undo only undoes your own changes). Receipts and wish pictures are copied through `taskromancer-sync-files/`. Deleting a shared budget only stops sharing it on this computer. New expenses in a shared budget get “who paid” = your name. No new Rust: uses `list_dir`, `file_mtime`, `read_text`, `write_bytes`, `read_image`, `paths_exist`. Tested with two simulated computers (join, edits both ways, conflicts, deletes, undo, pictures, order).
- **Achievements** (13 new, never punishing): first coin, first closed month, a month within the plan, 6 / 12 closed months, a goal reached, emergency fund covers 1 / 3 / 6 months of spending (goal checkbox “This is the emergency fund”, `g.safety`), cash count that matches, a settled debt, a wish bought after ripening, sharing a budget.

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
5. **Treasury**: all three releases of `docs/BUDGET-PLAN.md` are built (2.4.0, 2.5.0, 2.6.0). Next: he tests stats and sharing with his wife on two real computers and a real cloud folder (Google Drive desktop), then his notes.
6. Smaller ideas not done yet: templates for projects/quests, tags and @mentions in notes, settings search, cleanup of unused board image files, custom unit sprites (PNG with 2 frames, like the tile manager), signed installer (no blue SmartScreen warning).

## Things learned the hard way
- Shortcuts must use the physical key (`keyOf(e)`), the owner often has the Ukrainian layout on.
- Old Windows 10 fonts lack newer emoji (🪙🪵🪦🪓 showed as boxes), avoid emoji newer than Unicode 12 in the UI.
- In WebView2, `pointer capture` retargets dblclick to the stage; use `elementFromPoint`.
- Window commands in Rust must be `async` (deadlock on Windows otherwise); `dragDropEnabled=false` so HTML drag and drop works.
- Undo used to lose unsnapped changes (two notes were lost); that is why every handler is wrapped in `tracked`.

## Owner's own tools
- Aseprite MCP is connected on his computer (working folder `C:\tools\aseprite-mcp`). There is a layered hex tile template `taskromancer_hex_tile_template.aseprite` there (56×88: 16 px overhang, 64 px hex, 8 px cliff; layers: guides, `TILE (export this)` group with cliff, ground, details, tall objects, light). The PNG kit is in `docs/reference/taskromancer-hex-kit.zip`.
