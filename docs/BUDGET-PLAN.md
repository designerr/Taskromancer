# Treasury (budget) tab — agreed plan

Planned with the owner in the claude.ai chat on Dec 5, 2026. **Talk to him in Ukrainian.** Nothing here is built yet. Build in the three releases below, one at a time, and let him test each before the next.

Read `CLAUDE.md` first for how the app is built (one `src/index.html`, `state` + `normalize()`, `commit()`, `tracked()` undo, `data-act` actions, `keyOf(e)` shortcuts, Tauri commands in `src-tauri/src/lib.rs`). Everything new must follow those patterns, keep old saves loading, and be undoable.

## Why (his current spreadsheet)

He kept a monthly Google Sheet (screenshot: `docs/reference/budget-sheet-june-2025.png` if uploaded). What it shows and what to fix:
- Income: salary, side job, refunds, "carried from last month" typed by hand.
- Savings & investments (emergency fund "Подушка", "Капітал") with real / target / still to collect, **and** the same money typed again as monthly "expenses" → double entry.
- Mandatory bills with expected vs real (gas 50 vs 257: bills vary).
- Personal spending with expected / real / difference columns.
- Tithe ("Десятина") = 10% of income, typed by hand.
- Right side: where money physically is (card, cash ₴ / $ / €, PayPal) and "last check date" → wallets and reconciliation.
- "Unknown 622", "Unknown money 29" → discrepancies invented by hand.
- "3260/week" → he computes a weekly allowance by hand.
- Debts: person + amount, and one is an item ("bass Soundgear"), not money.
- No place to see comments, attach a receipt or a note.

## Decisions he made

- **Currencies: both modes**, a switch per budget:
  - *Main currency*: category targets in one currency; spending in other currencies converted at the **rate of the expense's date**; original amounts always stored.
  - *Per currency*: each currency column has its own target, no rates at all.
  - Switching modes loses nothing (originals are always kept).
  - Rates: Frankfurter (free, no key, `api.frankfurter.dev`), cached, works offline with the last rate, manual rate per expense allowed. Check UAH is covered; if not, National Bank of Ukraine's free API. Fetch through Rust (`reqwest`) on desktop.
- **Income: simple.** Record income entries; month header shows income / planned / free / spent / left. "Assign every unit" (zero-based) is an option, off by default.
- **Unspent category money resets** each month; per-category "roll over" checkbox (gifts, car repair accumulate).
- **Wallets from release 1**, all user-made (name, currency, emoji, colour; his banks changed, so **no preset bank names**). Balances, transfer, exchange at the exchange office's real rate, cash reconciliation ("count cash" → the difference becomes an automatic "Unknown" entry with a date; show last reconciliation per wallet). Currency columns can show currencies or wallets.
- **Tithe**: a setting, **on by default** (some users are not religious, they can switch it off). When on: a tithe category whose target is 10% (editable %) of income. Each income entry has a checkbox **"don't count for tithe"** (e.g. a compensation for last month). Any category target can be overridden by hand for one month.
- **Sharing with his wife**: a "Family" budget synced, plus personal budgets that stay on each computer. Sync without a server: both pick a shared Google Drive / Dropbox / OneDrive folder; each app writes **only its own change file** (append-only log of operations with unique ids, author, timestamp) and reads the others' files and merges. Expenses in the shared budget have **"who paid"**. Both use the desktop app (no phone version).
- **No import** of old spreadsheets. **No** hide-amounts mode.
- Extras he wants: **month closing**, **30-day cooling-off** in the wishlist, **events through tags**, **optional reminders** for payments (e.g. utilities).

## What to build

### Layout
New tab **Treasury** (theme words like other titles: e.g. Coffers / Plunder…), with sub-tabs **Budget · Goals · Debts · Wishlist · Stats**, and a budget switcher (Family / Personal …).

**Month strip at the top:**
```
Income 67 439 − Planned 78 023 = Free −10 584 ⚠
Spent 80 132 · Left −12 693 · Projected end of month −13 800
You can spend: 465/day · 3 260/week
```
- Free = income − sum of all targets (visible while planning, before spending).
- Projected = income − Σ max(target, spent) per category.
- Per day / week = what is left ÷ days (weeks) to the end of the month.

**Body:** left = Purse (unassigned expenses as chips, like Harvested time) + wallet balances; middle = sections with category rows; right = details panel of the selected expense or category.

### Release 1 — Budget
1. **Sections**: name, colour, emoji, reorder by drag, view all or one.
2. **Categories** in sections: name, emoji, colour, monthly target. Target type: fixed amount, **% of income**, or set by hand for this month. Row = bar spent vs target (green / yellow ≥80% / red over) with a **pace marker** ("where you should be today"), spent, target, left, currency / wallet columns. Roll-over checkbox.
3. **Quick entry** like the time harvest: type `4500 lunch` or `12€ taxi` → a chip in the Purse; default currency and wallet = last used. Drag a chip onto a category, or drag several categories onto a chip and split with sliders (reuse the harvest split editor). Ctrl+K action "spend …".
4. **Expense details** (click any expense): comment (💬 shown in lists, visible on hover), **receipt photos** (paste / drop / pick; store like board images in the data folder), a rich note (reuse the notes editor), tags, wallet, who paid, date (back-dating allowed), split. Click a category → all its expenses this month with comments.
5. **Income entries** with source, wallet, date, "don't count for tithe".
6. **Wallets**: balances, transfer, exchange, reconciliation (see decisions).
7. **Tithe setting** (see decisions).
8. **Month closing**: reconcile wallets, carry the remainder into next month's income automatically, roll-over categories accumulate, copy the plan to the next month (no more rebuilding the sheet).
9. **Export**: CSV (one row per split part, opens in Excel / Google Sheets) and JSON; current month or all history.
10. Everything undoable; old saves keep loading (`normalize()` defaults for the new state).

### Release 2 — Goals, debts, wishlist, recurring (built in 2.5.0)
- **Goals** (savings jars): target amount in a currency, optional date, planned monthly contribution → monthly need, status (on track / ahead / behind), projected date. Contributions and withdrawals in any currency; progress in the goal's currency. Shows **which wallets hold the money**. The planned contribution appears in the month plan automatically (fixes the double entry).
- **Debts both ways** (I owe / owed to me), **money or an item**, date, due date, note, **partial repayments** with history, optional "close → create income/expense", quiet reminder near the due date. In the shared budget the "who owes whom" balance between spouses lands here.
- **Wishlist**: name, price + currency, **link** (fetch title and picture from the page, the app already fetches images for boards), photo, note, priority. Optional **30-day cooling-off** ("ripens" for a month). "Bought" → creates an expense in a chosen category; "Save for it" → turns into a goal. Show the list total and what fits into this month's free money.
- **Recurring payments** (rent, utilities, subscriptions): appear in the Purse on their day as "waiting for payment"; for varying bills the expected amount = average of the last 3 months with a small history chart; confirm the real amount. **Optional reminder** per payment (days before, time of day; Windows notification).
- **Events through tags**: e.g. "Vacation August" across categories with its own budget.

### Owner's feedback on release 1 (2.4.0, Dec 5) — done in 2.5.0
He tested 2.4.0: everything works and saves. Three things to add:
1. **Albanian lek (ALL), required.** Add it to the currency list (symbol `L`, words `lek`, `lekë`, `леків`). Neither the NBU nor Frankfurter has ALL, so add a third rate source for currencies they lack: the free open currency-api by fawazahmed0, no key, has ALL and UAH with history: `https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@YYYY-MM-DD/v1/currencies/eur.json` (fallback `https://YYYY-MM-DD.currency-api.pages.dev/v1/currencies/eur.json`, latest at `latest.currency-api.pages.dev`). Values are "units per 1 EUR", keys in lower case. Store the source name with the rate like the others. Better still: any ISO code typed in the currency field should work if some source has it.
2. **Splitting by dragging several categories onto a chip is broken.** Now the first category dropped on a chip takes the whole amount, the chip leaves the Purse, and there is nothing left to drop the second one on. Fix: a category dropped on a chip only adds it to the split; the chip stays in the Purse (marked “splitting…”, details panel open) and every next category dropped on it divides the amount equally (then adjust with the sliders / amounts); a “Done” button (or clicking elsewhere) finishes it. Dropping a *chip onto a category* still puts the whole amount there at once. Test with 2 and 3 categories.
3. **Fee on transfers (and exchanges).** Optional “Fee” field in the transfer / exchange dialog (in the source wallet's currency). The source wallet goes down by amount + fee; the fee is recorded as a real expense (category “Bank fees”, created in Bills on first use, changeable), so it shows in the month and in the wallet history.

### Release 3 — Stats and sharing
- **Stats** like the Time tab: day / week / month / year / all, bars by section, plan vs actual, top categories, compared with last month, heatmap of spending days.
- **Sync with his wife** through the shared cloud folder (see decisions). Test merge with two simulated devices; ids must make duplicates impossible.
- Achievements in the app's spirit, never punishing (first goal reached, a month within plan, emergency fund milestones).

## Notes for the build
- Money as integers in minor units (cents) to avoid float errors.
- Rates stored with each converted expense (rate + date + source), never recomputed later.
- Reuse what exists: harvest chips and split editor, notes rich editor, board image storage, Time tab charts, `tinvoke` raw byte uploads, cloud folder picker.
- When done with each release, update `docs/HANDOFF.md`.
