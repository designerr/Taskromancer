# Almanac (calendar / planner) plan

Agreed with the owner on Dec 9, 2026. A separate tab, **Almanac**. It also shows everything with a date from the other tabs as switchable layers, without copying it.

## Decisions
- Name: **Almanac**.
- Week start: Monday by default, changeable in the Game menu. The setting applies to the Almanac, the widget and the Habits calendar.
- Countdowns do **not** go on the Quest Board. Instead, an event has a "show ahead" option (1 / 3 / 7 / 14 days before). Such events then appear in the top line next to the daily phrase / prompt. At most 2 show, the rest collapse into "+N".
- Week widget at the bottom of the left column (under Harvested Time). It can be switched off in the Game menu. It shows the **next 7 days from today**. Per day: up to 2 emoji with category-colour underlines, then "+N". Clicking an emoji opens that event in the Almanac; clicking the day opens that day.
- Widget filter in the Game menu: Mine / Partner's / Shared. Only "Mine" matters until sharing exists (release 3).
- Sharing later has three kinds of event:
  - mine: stays on this computer;
  - partner's: shown to me as a faded, hideable layer, not mixed into my own;
  - shared: both see it and edit it.
- Import from Google Calendar: not now (several accounts).

## Release 1 (2.8.0)
- `state.alm = { events, cats }`.
  - Event fields:
    - id, title, emoji, cat, date, time ('' = all day);
    - dur {n, u: min|h|d|mo};
    - rep {k: none|day|week|month|year, n, until}, skip[];
    - html description (rich editor);
    - count: none|to|since;
    - ahead (days, 0 = off);
    - who ('me').
- Month view and List view, side panel with the day and the event editor, search, category filter.
- Layers: campaign deadlines, debt due dates, regular payments. Clicking one opens it in its own tab.
- Counters (days until / days since) in the list view and the editor.
- Show-ahead notices in the top line, the week widget, and the Almanac settings in the Game menu.

## Built in 2.9.0 (owner asked after 2.8.0)
- Week view with 15-minute drag, year view, 24-hour time setting, calendars shared with anyone (separate from the budget).

## Release 2 (what is left)
- Faded logged time from Time in the week view ("plan vs actual").
- Floating dates: Nth weekday of a month, last weekday, only in chosen months.
- Moving one occurrence.
- Reminders N minutes/hours/days before, as Windows notifications; missed ones show quietly on start.
- Month descriptions / banners (art challenges).

## Release 3
- Links both ways: event ↔ quest / note / campaign / board, with a 📅 chip there.
- Saved filters.
- Pictures inside shared event descriptions (they don't travel yet).
