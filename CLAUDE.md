# Taskromancer — notes for Claude Code

Personal time and task tracker with a dark-fantasy / RPG skin, made for one person (the owner, an artist and game-art lead at Mind Studios) and maybe sold later. Windows desktop app built with **Tauri 2**; the same page also runs as a web page.

**Talk to the owner in Ukrainian.** The app UI is in English. He does not use git on the command line and works on GitHub through the browser, so explain GitHub steps click by click. He is not a programmer: say what changed in plain words, not in code terms.

Read `docs/HANDOFF.md` for the full history, every decision made so far and the open to-do list.

## Layout

```
src/index.html          the whole app: HTML + CSS + JS in one file (~5000 lines, ~590 KB)
src/mini.html           the mini timer window (300×96, frameless, always on top)
src/hall.html           the Hall of Deeds window (CSS-3D gallery, art in src/hall/); its data lives in state.hall in the main window
src/fonts/              local fonts (Rubik, Pixelify Sans, JetBrains Mono) + fonts.css
src-tauri/src/lib.rs    every Rust command, tray, windows, plugins
src-tauri/tauri.conf.json  version, window, updater pubkey, asset protocol scope
src-tauri/capabilities/default.json  windows: main, mini, board, hall
.github/workflows/main.yml  builds the NSIS installer on windows-latest and publishes a GitHub Release + latest.json
docs/                   handoff notes and the original concept material
```

`src/index.html` is the source of truth. The old web copy (published as a claude.ai artifact) differs only in loading Google Fonts instead of `fonts/fonts.css`.

## How the page is built (src/index.html)

Sections are marked with `/* ================= name ================= */`. Search for them instead of scrolling. Main ones, in order: pixel sprites, utils, state, domain, randomizer, sessions, themes, render, split editor, statistics, habits, time log, report + calculator, notes, actions, rich text runtime, drag & drop, settings, boards, atlas, achievements, full view, board window, comfort (setup, Ctrl+K, nudges, cloud copies), randomizer formulas, web links, boards ideas/notes, local links, compact timer, updates, desktop (Tauri), tick.

Core patterns, keep to them:
- **State**: one object `state`. `fresh()` gives defaults, `normalize(s)` upgrades old data (every new field needs a default there, old saves must keep loading). Saved to `localStorage['taskromancer-v1']` and, on desktop, to `%AppData%\com.taskromancer.app\data.json` through `deskSave()`.
- **Changing data**: mutate `state`, then `commit()` (save + re-render everything) or `softCommit()` / `save()` for typing.
- **Undo/redo**: every click action (`A_`), form (`FORMS`), field change (`onChange`) and drop (`onDrop`) is wrapped in `tracked(label, fn)`, which makes one undo step only if data changed. Code outside those handlers that changes data calls `snap(label)` first or wraps itself in `tracked`.
- **Clicks**: `data-act="name" data-id=… data-sub=…` → `A_[name](el, id, sub, e)`. Forms: `data-form` → `FORMS[name](form)`. Field edits are matched by `data-*` attributes in `onChange` and the `input` listener.
- **Keyboard**: shortcuts use `keyOf(e)` (physical key), never `e.key`, so they work in the Ukrainian layout.
- **Desktop**: `DESK` is true inside Tauri; call Rust with `tinvoke(cmd, args, opts)`. Binary data goes as a raw `Uint8Array` body with values in percent-encoded headers (see `save_board_image`, `copy_image_rgba`).
- **Themes**: `THEMES` (10 packs) give palette, title words, phrases and a pixel scene; scenes are SVG built from `pix(rows, palette)` sprites.
- No framework, no build step, no external JS. Keep it that way.

## Rust side (src-tauri)

Commands live in `lib.rs` and must be added to `generate_handler![…]`. Plugins: single-instance, autostart, dialog, notification, opener, window-state, updater. Extra crates: reqwest (rustls), arboard (clipboard), windows-sys (idle time, Windows only).

## Releasing

1. Bump the version in **three places**: `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml`, `package.json`, and `APP_VER` in `src/index.html`.
2. Push to `main` on github.com/designerr/Taskromancer. The workflow builds the installer (~10–20 min) and publishes a Release with `latest.json`.
3. Installed copies offer **Update** by themselves (the repo is public for this).

The updater signing key is the repository secret `TAURI_SIGNING_PRIVATE_KEY`. **Never commit a private key.** The public key is in `tauri.conf.json`.

Windows builds cannot be made on Linux; `cargo check` on Linux catches most Rust mistakes, the Windows-only code (`#[cfg(windows)]`) is only checked by the real build.

## Testing

There is no test suite in the repo. What worked well: open `src/index.html` in headless Chromium with Playwright, click through the feature, assert on `state`, and look at screenshots. To fake the desktop, inject `window.__TAURI__ = { core:{ invoke, convertFileSrc }, event:{ listen, emit } }` before the page loads. On first run a setup dialog opens; close it with `state.ui.onboarded=true; $('#dlg').close()`. Always also check old features still work (boards, atlas, time log, undo/redo, randomizer), since everything shares one file.

## The owner's rules of thumb

- No global hotkeys. No harsh animations. Nothing that punishes (streaks never reset achievements; gaps are fine).
- Ask before big changes; for small fixes just do them. Prefer shipping in small releases he can test.
- Data safety first: never drop old fields, keep backups working, everything undoable.
