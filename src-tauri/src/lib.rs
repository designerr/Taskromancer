//! Desktop shell for Taskromancer: file storage with daily backups, tray, mini timer,
//! notifications, autostart, file dialogs and the random reference image.

use base64::Engine;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::menu::{Menu, MenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_autostart::{MacosLauncher, ManagerExt};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_notification::NotificationExt;
use tauri_plugin_opener::OpenerExt;
use tauri_plugin_updater::UpdaterExt;
use tauri_plugin_window_state::{AppHandleExt, StateFlags, WindowExt};

const BACKUPS_KEPT: usize = 14;

/// Remember size, position, monitor and maximised state, but never restore a window as hidden.
fn state_flags() -> StateFlags {
    StateFlags::all() & !StateFlags::VISIBLE
}
const IMAGE_EXTS: [&str; 6] = ["png", "jpg", "jpeg", "webp", "gif", "bmp"];

fn err<E: std::fmt::Display>(e: E) -> String {
    e.to_string()
}

// ---------- where the data lives ----------
// The data can live in any folder (Settings → Data folder → Move…), e.g. on another drive. The app's own folder
// in %AppData% then keeps only location.json, which says where the data is, plus the Claude connector files
// and the window positions. Without location.json the data is in the app's own folder, as before.

const POINTER: &str = "location.json";
/// What a data folder holds; only these are copied when it moves and deleted with the old copy.
const DATA_ITEMS: [&str; 7] = ["data.json", "backups", "boards", "mcp", "hall", "decks", "refs"];

#[derive(serde::Serialize, serde::Deserialize, Default, Clone)]
struct Location {
    /// the data folder; empty = the app's own folder
    #[serde(default)]
    dir: String,
    /// the folder the data was moved away from, kept until the owner deletes or keeps it
    #[serde(default)]
    old: String,
}

/// The app's own folder in %AppData%.
fn base_dir(app: &AppHandle) -> Result<PathBuf, String> {
    let dir = app.path().app_data_dir().map_err(err)?;
    fs::create_dir_all(&dir).map_err(err)?;
    Ok(dir)
}

/// A broken location.json is an error, never a silent return to the old folder (that could hold an old copy).
fn read_location(base: &Path) -> Result<Location, String> {
    let path = base.join(POINTER);
    if !path.exists() {
        return Ok(Location::default());
    }
    let text = fs::read_to_string(&path).map_err(err)?;
    serde_json::from_str(text.trim_start_matches('\u{feff}')).map_err(|e| format!("{} is damaged: {e}", path.display()))
}

fn write_location(base: &Path, loc: &Location) -> Result<(), String> {
    let path = base.join(POINTER);
    if loc.dir.is_empty() && loc.old.is_empty() {
        if path.exists() {
            fs::remove_file(&path).map_err(err)?;
        }
        return Ok(());
    }
    let tmp = base.join("location.json.tmp");
    fs::write(&tmp, serde_json::to_string_pretty(loc).map_err(err)?).map_err(err)?;
    fs::rename(&tmp, &path).map_err(err)
}

fn data_dir(app: &AppHandle) -> Result<PathBuf, String> {
    let base = base_dir(app)?;
    let loc = read_location(&base)?;
    if loc.dir.is_empty() {
        return Ok(base);
    }
    let dir = PathBuf::from(&loc.dir);
    // never create it here: a missing folder means an unplugged drive, and saving somewhere else would split the data
    if dir.is_dir() {
        Ok(dir)
    } else {
        Err(format!("the data folder {} cannot be found. Is that drive connected?", loc.dir))
    }
}

/// Paths compared the Windows way: case and the last slash do not matter.
fn path_key(p: &Path) -> String {
    let s = p.to_string_lossy().replace('/', "\\").to_lowercase();
    s.trim_end_matches('\\').to_string()
}
fn same_path(a: &Path, b: &Path) -> bool {
    path_key(a) == path_key(b)
}
fn inside(child: &Path, parent: &Path) -> bool {
    path_key(child).starts_with(&(path_key(parent) + "\\"))
}

#[derive(serde::Serialize)]
struct LocationInfo {
    dir: String,
    base: String,
    old: String,
    ok: bool,
}

#[tauri::command]
fn data_location(app: AppHandle) -> Result<LocationInfo, String> {
    let base = base_dir(&app)?;
    let loc = read_location(&base)?;
    let dir = if loc.dir.is_empty() { base.clone() } else { PathBuf::from(&loc.dir) };
    Ok(LocationInfo { ok: dir.is_dir(), dir: dir.to_string_lossy().to_string(), base: base.to_string_lossy().to_string(), old: loc.old })
}

fn list_files(dir: &Path, out: &mut Vec<PathBuf>) -> Result<(), String> {
    for entry in fs::read_dir(dir).map_err(err)? {
        let path = entry.map_err(err)?.path();
        if path.is_dir() {
            list_files(&path, out)?;
        } else {
            out.push(path);
        }
    }
    Ok(())
}

/// Copies the data to a new folder, checks every file, and only then points the app there.
/// The old copy stays where it was until the owner deletes it (delete_old_data).
#[tauri::command]
async fn move_data(app: AppHandle, target: String) -> Result<String, String> {
    let handle = app.clone();
    tauri::async_runtime::spawn_blocking(move || move_data_now(&handle, &target)).await.map_err(err)?
}

fn move_data_now(app: &AppHandle, target: &str) -> Result<String, String> {
    let base = base_dir(app)?;
    let mut loc = read_location(&base)?;
    if !loc.old.is_empty() && Path::new(&loc.old).exists() {
        return Err(format!("the old copy in {} is still there. Delete it or keep it first.", loc.old));
    }
    let src = data_dir(app)?;
    let picked = PathBuf::from(target.trim());
    if !picked.is_absolute() || !picked.is_dir() {
        return Err("pick a folder that exists".into());
    }
    let home = same_path(&picked, &base);
    let empty = |d: &Path| fs::read_dir(d).map(|mut r| r.next().is_none()).unwrap_or(false);
    let dest = if home || empty(&picked) { picked.clone() } else { picked.join("Taskromancer Data") };
    if same_path(&dest, &src) {
        return Err("the data is already in that folder".into());
    }
    if inside(&dest, &src) || inside(&src, &dest) {
        return Err("pick a folder outside the current data folder".into());
    }
    if !home && dest.exists() && !empty(&dest) {
        return Err(format!("{} already has files in it. Pick an empty folder.", dest.display()));
    }
    let created = !dest.exists();
    fs::create_dir_all(&dest).map_err(err)?;

    // what to copy: the data file, backups, board pictures and the connector's inbox
    let mut files = Vec::new();
    for name in DATA_ITEMS {
        let p = src.join(name);
        if p.is_dir() {
            list_files(&p, &mut files)?;
        } else if p.is_file() {
            files.push(p);
        }
    }
    let total: u64 = files.iter().map(|f| fs::metadata(f).map(|m| m.len()).unwrap_or(0)).sum();
    let mut done: u64 = 0;
    let mut last_pct = 0;
    let mut copy_all = || -> Result<(), String> {
        for f in &files {
            let rel = f.strip_prefix(&src).map_err(err)?;
            let to = dest.join(rel);
            if let Some(parent) = to.parent() {
                fs::create_dir_all(parent).map_err(err)?;
            }
            fs::copy(f, &to).map_err(|e| format!("could not copy {}: {e}", rel.display()))?;
            done += fs::metadata(f).map(|m| m.len()).unwrap_or(0);
            let pct = if total > 0 { done * 100 / total } else { 100 };
            if pct != last_pct {
                last_pct = pct;
                let _ = app.emit("data-move", pct);
            }
        }
        // check: every file is there with the same size, and the data file is the same byte for byte
        for f in &files {
            let rel = f.strip_prefix(&src).map_err(err)?;
            let a = fs::metadata(f).map_err(err)?.len();
            let b = fs::metadata(dest.join(rel)).map_err(|_| format!("{} is missing in the new folder", rel.display()))?.len();
            if a != b {
                return Err(format!("{} did not copy completely", rel.display()));
            }
        }
        if src.join("data.json").exists() && fs::read(src.join("data.json")).map_err(err)? != fs::read(dest.join("data.json")).map_err(err)? {
            return Err("the data file did not copy correctly".into());
        }
        Ok(())
    };
    if let Err(e) = copy_all() {
        // nothing has switched; take back what this move copied (into the app's own folder it only overwrote its own files)
        if !home {
            for name in DATA_ITEMS {
                let p = dest.join(name);
                let _ = if p.is_dir() { fs::remove_dir_all(&p) } else { fs::remove_file(&p) };
            }
            if created {
                let _ = fs::remove_dir(&dest);
            }
        }
        return Err(format!("{e}. Nothing was changed, your data is where it was."));
    }

    loc.dir = if home { String::new() } else { dest.to_string_lossy().to_string() };
    loc.old = src.to_string_lossy().to_string();
    write_location(&base, &loc)?;
    let _ = app.asset_protocol_scope().allow_directory(dest.join("boards"), true);
    Ok(dest.to_string_lossy().to_string())
}

/// After a move: delete the old copy (keep = false) or keep it as it is and stop asking (keep = true).
#[tauri::command]
fn forget_old_data(app: AppHandle, keep: bool) -> Result<(), String> {
    let base = base_dir(&app)?;
    let mut loc = read_location(&base)?;
    if loc.old.is_empty() {
        return Ok(());
    }
    let old = PathBuf::from(&loc.old);
    if !keep && old.exists() {
        if same_path(&old, &data_dir(&app)?) {
            return Err("that is the folder in use now".into());
        }
        // only what the app itself put there; anything else in that folder stays
        for name in DATA_ITEMS.iter().chain(["data.json.tmp"].iter()) {
            let p = old.join(name);
            if p.is_dir() {
                fs::remove_dir_all(&p).map_err(err)?;
            } else if p.is_file() {
                fs::remove_file(&p).map_err(err)?;
            }
        }
        if !same_path(&old, &base) {
            let _ = fs::remove_dir(&old); // only if it is empty now
        }
    }
    loc.old.clear();
    write_location(&base, &loc)
}

fn mtime_ms(path: &Path) -> u64 {
    fs::metadata(path)
        .and_then(|m| m.modified())
        .ok()
        .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

/// Reads a text file as UTF-8, falling back to Windows-1251 (old Cyrillic .txt files).
fn read_any_text(path: &Path) -> Result<String, String> {
    let bytes = fs::read(path).map_err(err)?;
    let bytes = bytes.strip_prefix(&[0xEF, 0xBB, 0xBF]).unwrap_or(&bytes).to_vec();
    match String::from_utf8(bytes) {
        Ok(s) => Ok(s),
        Err(e) => {
            let raw = e.into_bytes();
            let (text, _, _) = encoding_rs::WINDOWS_1251.decode(&raw);
            Ok(text.into_owned())
        }
    }
}

// ---------- state on disk ----------

#[tauri::command]
fn load_state(app: AppHandle) -> Result<Option<String>, String> {
    let path = data_dir(&app)?.join("data.json");
    if path.exists() {
        Ok(Some(fs::read_to_string(path).map_err(err)?))
    } else {
        Ok(None)
    }
}

/// Keeps only the newest `keep` files whose names start with `prefix`.
fn prune(dir: &Path, prefix: &str, keep: usize) {
    if let Ok(rd) = fs::read_dir(dir) {
        let mut files: Vec<PathBuf> = rd
            .filter_map(|e| e.ok().map(|e| e.path()))
            .filter(|p| p.file_name().and_then(|n| n.to_str()).map(|n| n.starts_with(prefix) && n.ends_with(".json")).unwrap_or(false))
            .collect();
        files.sort();
        while files.len() > keep {
            let old = files.remove(0);
            let _ = fs::remove_file(old);
        }
    }
}

/// Writes the state atomically and keeps backups: one per hour for two days, one per day for two weeks.
#[tauri::command]
fn save_state(app: AppHandle, json: String, day: String, hour: Option<String>) -> Result<(), String> {
    let dir = data_dir(&app)?;
    let tmp = dir.join("data.json.tmp");
    fs::write(&tmp, &json).map_err(err)?;
    fs::rename(&tmp, dir.join("data.json")).map_err(err)?;

    let backups = dir.join("backups");
    fs::create_dir_all(&backups).map_err(err)?;
    let clean = |s: &str| -> String { s.chars().filter(|c| c.is_ascii_digit() || *c == '-').collect() };
    let d = clean(&day);
    if !d.is_empty() {
        fs::write(backups.join(format!("data-{d}.json")), &json).map_err(err)?;
    }
    if let Some(h) = hour.map(|h| clean(&h)).filter(|h| !h.is_empty()) {
        fs::write(backups.join(format!("hour-{h}.json")), &json).map_err(err)?;
    }
    prune(&backups, "data-", BACKUPS_KEPT);
    prune(&backups, "hour-", 48);
    Ok(())
}

#[tauri::command]
fn reveal_data(app: AppHandle) -> Result<(), String> {
    let dir = data_dir(&app)?;
    app.opener().open_path(dir.to_string_lossy().to_string(), None::<&str>).map_err(err)
}

// ---------- files ----------

#[tauri::command]
fn read_text(path: String) -> Result<(String, u64), String> {
    let p = PathBuf::from(&path);
    Ok((read_any_text(&p)?, mtime_ms(&p)))
}

#[tauri::command]
fn file_mtime(path: String) -> u64 {
    mtime_ms(Path::new(&path))
}

#[tauri::command]
async fn pick_txt_files(app: AppHandle) -> Vec<String> {
    app.dialog()
        .file()
        .add_filter("Text files", &["txt"])
        .blocking_pick_files()
        .unwrap_or_default()
        .into_iter()
        .map(|f| f.to_string())
        .collect()
}

#[tauri::command]
async fn pick_folder(app: AppHandle) -> Option<String> {
    app.dialog().file().blocking_pick_folder().map(|f| f.to_string())
}

/// Asks where to save, then writes the text. Returns false when the person cancels.
#[tauri::command]
async fn save_dialog(app: AppHandle, name: String, text: String) -> Result<bool, String> {
    let picked = app.dialog().file().set_file_name(&name).blocking_save_file();
    match picked.and_then(|f| f.into_path().ok()) {
        Some(path) => {
            fs::write(path, text).map_err(err)?;
            Ok(true)
        }
        None => Ok(false),
    }
}

/// Picks a random image from a folder and returns its path plus a data URL to show it.
#[tauri::command]
fn random_image(folder: String, avoid: Option<String>) -> Result<Option<(String, String)>, String> {
    let mut images: Vec<PathBuf> = fs::read_dir(&folder)
        .map_err(err)?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| {
            p.extension()
                .and_then(|x| x.to_str())
                .map(|x| IMAGE_EXTS.contains(&x.to_lowercase().as_str()))
                .unwrap_or(false)
        })
        .collect();
    if images.is_empty() {
        return Ok(None);
    }
    if images.len() > 1 {
        if let Some(a) = avoid {
            images.retain(|p| p.to_string_lossy() != a);
        }
    }
    let seed = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    let path = &images[(seed % images.len() as u128) as usize];
    let bytes = fs::read(path).map_err(err)?;
    let ext = path.extension().and_then(|x| x.to_str()).unwrap_or("png").to_lowercase();
    let mime = match ext.as_str() {
        "jpg" | "jpeg" => "image/jpeg",
        "webp" => "image/webp",
        "gif" => "image/gif",
        "bmp" => "image/bmp",
        _ => "image/png",
    };
    let url = format!("data:{mime};base64,{}", base64::engine::general_purpose::STANDARD.encode(bytes));
    Ok(Some((path.to_string_lossy().to_string(), url)))
}

#[tauri::command]
async fn pick_any_files(app: AppHandle) -> Vec<String> {
    app.dialog()
        .file()
        .blocking_pick_files()
        .unwrap_or_default()
        .into_iter()
        .map(|f| f.to_string())
        .collect()
}

/// Which of these paths exist right now (used to grey out moved or deleted links).
#[tauri::command]
fn paths_exist(paths: Vec<String>) -> Vec<bool> {
    paths.iter().map(|p| Path::new(p).exists()).collect()
}

/// Names in a folder with a flag for sub-folders, used to turn a course folder into a checklist.
/// Every image in a folder and its subfolders (two levels), for picking random references.
#[tauri::command]
fn list_images(folder: String) -> Result<Vec<String>, String> {
    fn walk(dir: &Path, depth: u8, out: &mut Vec<String>) {
        if let Ok(rd) = fs::read_dir(dir) {
            for e in rd.filter_map(|e| e.ok()) {
                let p = e.path();
                if p.is_dir() {
                    if depth < 2 { walk(&p, depth + 1, out); }
                } else if p.extension().and_then(|x| x.to_str()).map(|x| IMAGE_EXTS.contains(&x.to_lowercase().as_str())).unwrap_or(false) {
                    out.push(p.to_string_lossy().to_string());
                }
            }
        }
    }
    let root = PathBuf::from(&folder);
    if !root.is_dir() {
        return Err("folder not found".into());
    }
    let mut out = Vec::new();
    walk(&root, 0, &mut out);
    out.sort();
    Ok(out)
}

/// Reads one image file (only image types) so the page can show it.
#[tauri::command]
fn read_image(path: String) -> Result<tauri::ipc::Response, String> {
    let p = PathBuf::from(&path);
    let ok = p.extension().and_then(|x| x.to_str()).map(|x| IMAGE_EXTS.contains(&x.to_lowercase().as_str())).unwrap_or(false);
    if !ok {
        return Err("not an image file".into());
    }
    Ok(tauri::ipc::Response::new(fs::read(&p).map_err(err)?))
}

/// Seconds since the last keyboard or mouse input anywhere in Windows (0 on other systems).
#[tauri::command]
#[allow(unreachable_code)]
fn idle_secs() -> u64 {
    #[cfg(windows)]
    {
        use windows_sys::Win32::System::SystemInformation::GetTickCount;
        use windows_sys::Win32::UI::Input::KeyboardAndMouse::{GetLastInputInfo, LASTINPUTINFO};
        let mut lii = LASTINPUTINFO { cbSize: std::mem::size_of::<LASTINPUTINFO>() as u32, dwTime: 0 };
        let ok = unsafe { GetLastInputInfo(&mut lii) };
        if ok != 0 {
            let tick = unsafe { GetTickCount() };
            return (tick.wrapping_sub(lii.dwTime) / 1000) as u64;
        }
        return 0;
    }
    0
}

/// Interface size: the main window's own zoom, so every coordinate stays consistent.
#[tauri::command]
async fn set_zoom(app: AppHandle, scale: f64) -> Result<(), String> {
    if let Some(w) = app.get_webview_window("main") {
        w.set_zoom(scale.clamp(0.7, 1.6)).map_err(err)?;
    }
    Ok(())
}

/// A copy of the data in a folder the person picked (Google Drive, Dropbox…), keeping the newest `keep`.
#[tauri::command]
fn cloud_backup(folder: String, json: String, stamp: String, keep: usize) -> Result<String, String> {
    let dir = PathBuf::from(&folder);
    if !dir.is_dir() {
        return Err("folder not found".into());
    }
    let stamp: String = stamp.chars().filter(|c| c.is_ascii_digit() || *c == '-').collect();
    let path = dir.join(format!("taskromancer-{stamp}.json"));
    let tmp = dir.join(format!("taskromancer-{stamp}.json.tmp"));
    fs::write(&tmp, &json).map_err(err)?;
    fs::rename(&tmp, &path).map_err(err)?;
    prune(&dir, "taskromancer-", keep.max(1));
    Ok(path.to_string_lossy().to_string())
}

/// Puts a picture on the system clipboard (raw RGBA pixels, width and height in the headers).
#[tauri::command]
fn copy_image_rgba(request: tauri::ipc::Request<'_>) -> Result<(), String> {
    let bytes = raw_body(&request)?;
    let w: usize = header(&request, "w").and_then(|v| v.parse().ok()).ok_or("missing width")?;
    let h: usize = header(&request, "h").and_then(|v| v.parse().ok()).ok_or("missing height")?;
    if w * h * 4 != bytes.len() {
        return Err("picture size does not match".into());
    }
    let mut cb = arboard::Clipboard::new().map_err(err)?;
    cb.set_image(arboard::ImageData { width: w, height: h, bytes: std::borrow::Cow::Borrowed(bytes) }).map_err(err)
}

// ---------- references: the owner's own picture folders ----------
// The pictures stay where they are and are only read. The data folder keeps `refs`: the list of files of every folder
// (index-<id>.json), small previews of the pictures that were looked at (thumbs) and which ones were already drawn (seen.json).
// The folders can be on a slow external drive, so everything here runs off the main thread.

fn refs_dir(app: &AppHandle) -> Result<PathBuf, String> {
    let d = data_dir(app)?.join("refs");
    fs::create_dir_all(d.join("thumbs")).map_err(err)?;
    Ok(d)
}

async fn off_main<T: Send + 'static>(f: impl FnOnce() -> Result<T, String> + Send + 'static) -> Result<T, String> {
    tauri::async_runtime::spawn_blocking(f).await.map_err(err)?
}

fn write_whole(path: &Path, text: &str) -> Result<(), String> {
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, text).map_err(err)?;
    fs::rename(&tmp, path).map_err(err)
}

/// System folders and hidden dot-folders never hold references.
fn ref_skip(name: &str) -> bool {
    name.starts_with('.') || name.starts_with('$') || name.eq_ignore_ascii_case("System Volume Information")
}

#[derive(serde::Serialize)]
struct RefInit {
    dir: String,
    thumbs: Vec<String>,
    seen: String,
}

/// Allows the chosen folders for display; returns where the previews are, which ones exist and what was already drawn.
#[tauri::command]
async fn ref_init(app: AppHandle, folders: Vec<String>) -> Result<RefInit, String> {
    off_main(move || {
        let thumbs = refs_dir(&app)?.join("thumbs");
        let scope = app.asset_protocol_scope();
        let _ = scope.allow_directory(&thumbs, true);
        for f in &folders {
            if Path::new(f).is_absolute() {
                let _ = scope.allow_directory(f, true);
            }
        }
        let names = fs::read_dir(&thumbs).map_err(err)?.flatten().map(|e| e.file_name().to_string_lossy().to_string()).collect();
        let seen = fs::read_to_string(refs_dir(&app)?.join("seen.json")).unwrap_or_default();
        Ok(RefInit { dir: thumbs.to_string_lossy().to_string(), thumbs: names, seen })
    })
    .await
}

/// The folders right inside a folder.
#[tauri::command]
async fn ref_dirs(path: String) -> Result<Vec<String>, String> {
    off_main(move || {
        let mut out: Vec<String> = fs::read_dir(&path)
            .map_err(err)?
            .flatten()
            .filter(|e| e.file_type().map(|t| t.is_dir()).unwrap_or(false))
            .map(|e| e.file_name().to_string_lossy().to_string())
            .filter(|n| !ref_skip(n))
            .collect();
        out.sort_by_key(|n| n.to_lowercase());
        Ok(out)
    })
    .await
}

/// Which of the folders can be reached now (an external drive may be unplugged).
#[tauri::command]
async fn ref_online(paths: Vec<String>) -> Result<Vec<bool>, String> {
    off_main(move || Ok(paths.iter().map(|p| Path::new(p).is_dir()).collect())).await
}

fn index_path(app: &AppHandle, id: &str) -> Result<PathBuf, String> {
    Ok(refs_dir(app)?.join(format!("index-{}.json", plain_name(id)?)))
}

/// The saved list of a folder's pictures, so the slow drive is not walked again on every start.
#[tauri::command]
async fn ref_index(app: AppHandle, id: String) -> Result<Option<String>, String> {
    off_main(move || Ok(fs::read_to_string(index_path(&app, &id)?).ok())).await
}

#[derive(serde::Serialize, Default)]
struct RefIndex {
    /// folders relative to the chosen one, "" = itself
    dirs: Vec<String>,
    /// (which folder, file name)
    files: Vec<(usize, String)>,
    /// folders that could not be read
    errors: usize,
    /// the ticks this list was made with
    rule: String,
}

/// Lists the pictures of a folder by name only; no picture is opened.
/// `on`: the first-level folders to go into ("." = files lying right in the folder), None = everything.
/// `off`: deeper folders to leave out. What is not ticked is never entered.
#[tauri::command]
async fn ref_scan(app: AppHandle, id: String, path: String, on: Option<Vec<String>>, off: Vec<String>, rule: String) -> Result<String, String> {
    off_main(move || {
        let root = PathBuf::from(&path);
        if !root.is_absolute() || !root.is_dir() {
            return Err(format!("{path} cannot be found. Is that drive connected?"));
        }
        let to = index_path(&app, &id)?;
        let mut ix = RefIndex { rule, ..Default::default() };
        let mut todo: Vec<String> = vec![String::new()];
        let mut told = 0;
        while let Some(rel) = todo.pop() {
            let entries = match fs::read_dir(if rel.is_empty() { root.clone() } else { root.join(&rel) }) {
                Ok(e) => e,
                Err(_) => {
                    ix.errors += 1;
                    continue;
                }
            };
            let at = ix.dirs.len();
            ix.dirs.push(rel.clone());
            let loose = !rel.is_empty() || on.as_ref().map(|l| l.iter().any(|x| x == ".")).unwrap_or(true);
            let mut subs = Vec::new();
            let mut names = Vec::new();
            for e in entries.flatten() {
                let name = e.file_name().to_string_lossy().to_string();
                let Ok(kind) = e.file_type() else { continue };
                if ref_skip(&name) {
                    continue;
                }
                if kind.is_dir() {
                    let sub = if rel.is_empty() { name.clone() } else { format!("{rel}\\{name}") };
                    let picked = !rel.is_empty() || on.as_ref().map(|l| l.contains(&name)).unwrap_or(true);
                    if picked && !off.contains(&sub) {
                        subs.push(sub);
                    }
                } else if loose && kind.is_file() {
                    let ext = Path::new(&name).extension().and_then(|x| x.to_str()).unwrap_or("").to_lowercase();
                    if IMAGE_EXTS.contains(&ext.as_str()) {
                        names.push(name);
                    }
                }
            }
            names.sort_by_key(|n| n.to_lowercase());
            ix.files.extend(names.into_iter().map(|n| (at, n)));
            subs.sort_by_key(|n| std::cmp::Reverse(n.to_lowercase()));
            todo.extend(subs);
            if ix.files.len() >= told + 500 {
                told = ix.files.len();
                let _ = app.emit("ref-scan", told);
            }
        }
        if !root.is_dir() {
            return Err("the drive was disconnected while reading. The old list is kept.".into());
        }
        let _ = app.asset_protocol_scope().allow_directory(&root, true);
        let text = serde_json::to_string(&ix).map_err(err)?;
        write_whole(&to, &text)?;
        Ok(text)
    })
    .await
}

#[tauri::command]
async fn save_ref_thumb(app: AppHandle, request: tauri::ipc::Request<'_>) -> Result<(), String> {
    let name = header(&request, "name").unwrap_or_default();
    let path = refs_dir(&app)?.join("thumbs").join(plain_name(&name)?);
    fs::write(path, raw_body(&request)?).map_err(err)
}

#[tauri::command]
async fn save_ref_seen(app: AppHandle, json: String) -> Result<(), String> {
    write_whole(&refs_dir(&app)?.join("seen.json"), &json)
}

/// Deletes previews made by the app: the named ones, or with `all` every preview and the list of that folder.
/// The pictures themselves are never touched.
#[tauri::command]
async fn ref_forget(app: AppHandle, id: String, names: Vec<String>, all: bool) -> Result<(), String> {
    off_main(move || {
        let thumbs = refs_dir(&app)?.join("thumbs");
        for n in &names {
            let _ = fs::remove_file(thumbs.join(plain_name(n)?));
        }
        if all {
            let start = format!("{}-", plain_name(&id)?);
            for e in fs::read_dir(&thumbs).map_err(err)?.flatten() {
                if e.file_name().to_string_lossy().starts_with(&start) {
                    let _ = fs::remove_file(e.path());
                }
            }
            let _ = fs::remove_file(index_path(&app, &id)?);
        }
        Ok(())
    })
    .await
}

#[tauri::command]
fn list_dir(path: String) -> Result<Vec<(String, bool)>, String> {
    let mut out: Vec<(String, bool)> = fs::read_dir(&path)
        .map_err(err)?
        .filter_map(|e| e.ok())
        .map(|e| (e.file_name().to_string_lossy().to_string(), e.path().is_dir()))
        .collect();
    out.sort();
    Ok(out)
}

#[tauri::command]
fn reveal_path(app: AppHandle, path: String) -> Result<(), String> {
    app.opener().reveal_item_in_dir(path).map_err(err)
}

/// Returns (version, notes) when a newer signed release is published.
#[tauri::command]
async fn check_update(app: AppHandle) -> Result<Option<(String, String)>, String> {
    let updater = app.updater().map_err(err)?;
    match updater.check().await.map_err(err)? {
        Some(u) => Ok(Some((u.version.clone(), u.body.clone().unwrap_or_default()))),
        None => Ok(None),
    }
}

#[tauri::command]
async fn install_update(app: AppHandle) -> Result<(), String> {
    let updater = app.updater().map_err(err)?;
    if let Some(update) = updater.check().await.map_err(err)? {
        let _ = app.save_window_state(state_flags());
        update.download_and_install(|_, _| {}, || {}).await.map_err(err)?;
        app.restart();
    }
    Ok(())
}

/// Opens a web link (Jira etc.) in the default browser.
#[tauri::command]
fn open_url(app: AppHandle, url: String) -> Result<(), String> {
    if !(url.starts_with("http://") || url.starts_with("https://")) {
        return Err("only web links can be opened".into());
    }
    app.opener().open_url(url, None::<&str>).map_err(err)
}

// ---------- boards: reference images live as files next to the data ----------

fn boards_dir(app: &AppHandle) -> Result<PathBuf, String> {
    let dir = data_dir(app)?.join("boards");
    fs::create_dir_all(&dir).map_err(err)?;
    Ok(dir)
}

fn raw_body<'a>(request: &'a tauri::ipc::Request<'_>) -> Result<&'a [u8], String> {
    match request.body() {
        tauri::ipc::InvokeBody::Raw(bytes) => Ok(bytes),
        _ => Err("expected raw bytes".into()),
    }
}

/// Header values arrive percent-encoded so that any file name survives the trip.
fn header(request: &tauri::ipc::Request<'_>, key: &str) -> Option<String> {
    let value = request.headers().get(key)?.to_str().ok()?;
    let bytes = value.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            if let Ok(v) = u8::from_str_radix(&value[i + 1..i + 3], 16) {
                out.push(v);
                i += 3;
                continue;
            }
        }
        out.push(bytes[i]);
        i += 1;
    }
    Some(String::from_utf8_lossy(&out).into_owned())
}

/// Downloads an image dragged in from a browser (the page itself can't, browsers block cross-site reads).
#[tauri::command]
async fn fetch_image(url: String) -> Result<tauri::ipc::Response, String> {
    if !(url.starts_with("http://") || url.starts_with("https://")) {
        return Err("only web addresses can be downloaded".into());
    }
    let origin = url.splitn(4, '/').take(3).collect::<Vec<_>>().join("/") + "/";
    let client = reqwest::Client::builder()
        .user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
        .timeout(std::time::Duration::from_secs(30))
        .build()
        .map_err(err)?;
    let resp = client
        .get(&url)
        .header("Referer", origin)
        .header("Accept", "image/avif,image/webp,image/png,image/jpeg,image/*;q=0.8,*/*;q=0.5")
        .send()
        .await
        .map_err(err)?
        .error_for_status()
        .map_err(err)?;
    let bytes = resp.bytes().await.map_err(err)?;
    if bytes.len() > 80 * 1024 * 1024 {
        return Err("that image is larger than 80 MB".into());
    }
    Ok(tauri::ipc::Response::new(bytes.to_vec()))
}

// ---------- Hall of Deeds: a gallery window; its pictures live as files in a folder of their own ----------

/// The pictures folder: `dir`, or `hall` in the data folder when empty. Made if missing and allowed for display.
fn hall_pictures(app: &AppHandle, dir: &str) -> Result<PathBuf, String> {
    let d = if dir.trim().is_empty() { data_dir(app)?.join("hall") } else { PathBuf::from(dir.trim()) };
    if !d.is_absolute() {
        return Err("the pictures folder must be a full path".into());
    }
    fs::create_dir_all(&d).map_err(err)?;
    let _ = app.asset_protocol_scope().allow_directory(&d, true);
    Ok(d)
}

fn plain_name(name: &str) -> Result<&str, String> {
    if name.is_empty() || name.contains('/') || name.contains('\\') || name.contains("..") {
        Err("bad file name".into())
    } else {
        Ok(name)
    }
}

#[tauri::command]
async fn hall_dir(app: AppHandle, dir: String) -> Result<String, String> {
    Ok(hall_pictures(&app, &dir)?.to_string_lossy().to_string())
}

#[tauri::command]
async fn save_hall_image(app: AppHandle, request: tauri::ipc::Request<'_>) -> Result<String, String> {
    static COUNTER: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let bytes = raw_body(&request)?;
    let dir = hall_pictures(&app, &header(&request, "dir").unwrap_or_default())?;
    let ext: String = header(&request, "ext").unwrap_or_default().chars().filter(|c| c.is_ascii_alphanumeric()).take(5).collect();
    let ext = if ext.is_empty() { "webp".to_string() } else { ext };
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
    let n = COUNTER.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    let name = format!("hall-{stamp}-{n}.{ext}");
    fs::write(dir.join(&name), bytes).map_err(err)?;
    Ok(name)
}

/// Moves the hall's pictures to another folder: the named files and every `hall-…` file there (pictures taken off the wall
/// stay too, so Undo can bring them back). Copy, check sizes, then remove the originals.
#[tauri::command]
async fn move_hall_images(app: AppHandle, from: String, to: String, names: Vec<String>) -> Result<String, String> {
    let handle = app.clone();
    tauri::async_runtime::spawn_blocking(move || -> Result<String, String> {
        let a = hall_pictures(&handle, &from)?;
        let b = hall_pictures(&handle, &to)?;
        if same_path(&a, &b) {
            return Ok(b.to_string_lossy().to_string());
        }
        let mut all: Vec<String> = names;
        if let Ok(rd) = fs::read_dir(&a) {
            for e in rd.flatten() {
                let n = e.file_name().to_string_lossy().to_string();
                if n.starts_with("hall-") && e.path().is_file() && !all.contains(&n) {
                    all.push(n);
                }
            }
        }
        let mut moved = Vec::new();
        for name in &all {
            let n = plain_name(name)?;
            let src = a.join(n);
            if !src.is_file() {
                continue;
            }
            let dst = b.join(n);
            fs::copy(&src, &dst).map_err(|e| format!("could not copy {n}: {e}. Nothing was changed."))?;
            if fs::metadata(&src).map_err(err)?.len() != fs::metadata(&dst).map_err(err)?.len() {
                return Err(format!("{n} did not copy completely. Nothing was changed."));
            }
            moved.push(src);
        }
        for src in moved {
            let _ = fs::remove_file(src);
        }
        Ok(b.to_string_lossy().to_string())
    })
    .await
    .map_err(err)?
}

#[derive(serde::Deserialize)]
struct DeckFile {
    path: String,
    text: String,
}

/// Copies the randomizer decks' text files into `decks` in the data folder, so they move with the data.
/// A file that is gone is written from the deck's last copy. The originals are left where they are.
/// Returns the new path for each deck, in the same order.
#[tauri::command]
async fn gather_decks(app: AppHandle, decks: Vec<DeckFile>) -> Result<Vec<String>, String> {
    let dir = data_dir(&app)?.join("decks");
    tauri::async_runtime::spawn_blocking(move || -> Result<Vec<String>, String> {
        fs::create_dir_all(&dir).map_err(err)?;
        let mut out = Vec::new();
        for d in decks {
            let src = PathBuf::from(&d.path);
            if src.parent().map_or(false, |p| same_path(p, &dir)) && src.is_file() {
                out.push(d.path);
                continue;
            }
            let content = fs::read(&src).unwrap_or_else(|_| d.text.into_bytes());
            let raw = src.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default();
            let clean: String = raw.chars().map(|c| if "<>:\"/\\|?*".contains(c) || c.is_control() { '_' } else { c }).collect();
            let clean = if clean.trim().is_empty() { "deck.txt".to_string() } else { clean };
            let (stem, ext) = match clean.rfind('.') {
                Some(i) if i > 0 => (clean[..i].to_string(), clean[i..].to_string()),
                _ => (clean.clone(), String::new()),
            };
            // the same name taken by another file: "name (2).txt"; the very same text: reuse it
            let mut n = 1;
            let dst = loop {
                let name = if n == 1 { format!("{stem}{ext}") } else { format!("{stem} ({n}){ext}") };
                let p = dir.join(name);
                if !p.exists() || fs::read(&p).map_or(false, |b| b == content) {
                    break p;
                }
                n += 1;
            };
            if !dst.exists() {
                fs::write(&dst, &content).map_err(err)?;
            }
            out.push(dst.to_string_lossy().to_string());
        }
        Ok(out)
    })
    .await
    .map_err(err)?
}

#[tauri::command]
async fn open_hall_window(app: AppHandle) -> Result<(), String> {
    if let Some(w) = app.get_webview_window("hall") {
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(());
    }
    let w = WebviewWindowBuilder::new(&app, "hall", WebviewUrl::App("hall.html".into()))
        .title("Hall of Deeds")
        .inner_size(1280.0, 800.0)
        .min_inner_size(640.0, 420.0)
        .center()
        .disable_drag_drop_handler()
        .build()
        .map_err(err)?;
    let _ = w.set_focus();
    Ok(())
}

#[tauri::command]
fn board_dir(app: AppHandle) -> Result<String, String> {
    Ok(boards_dir(&app)?.to_string_lossy().to_string())
}

#[tauri::command]
fn save_board_image(app: AppHandle, request: tauri::ipc::Request<'_>) -> Result<String, String> {
    static COUNTER: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let bytes = raw_body(&request)?;
    let ext: String = header(&request, "ext").unwrap_or_default().chars().filter(|c| c.is_ascii_alphanumeric()).take(5).collect();
    let ext = if ext.is_empty() { "png".to_string() } else { ext };
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
    let n = COUNTER.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    let name = format!("img-{stamp}-{n}.{ext}");
    fs::write(boards_dir(&app)?.join(&name), bytes).map_err(err)?;
    Ok(name)
}

#[tauri::command]
fn read_board_image(app: AppHandle, name: String) -> Result<tauri::ipc::Response, String> {
    if name.contains('/') || name.contains('\\') || name.contains("..") {
        return Err("bad file name".into());
    }
    let bytes = fs::read(boards_dir(&app)?.join(name)).map_err(err)?;
    Ok(tauri::ipc::Response::new(bytes))
}

/// Asks where to save, then writes the bytes (board exports). Returns false when cancelled.
#[tauri::command]
async fn save_bytes_dialog(app: AppHandle, request: tauri::ipc::Request<'_>) -> Result<bool, String> {
    let bytes = raw_body(&request)?.to_vec();
    let name = header(&request, "name").unwrap_or_else(|| "export.png".into());
    let picked = app.dialog().file().set_file_name(&name).blocking_save_file();
    match picked.and_then(|f| f.into_path().ok()) {
        Some(path) => {
            fs::write(path, bytes).map_err(err)?;
            Ok(true)
        }
        None => Ok(false),
    }
}

#[tauri::command]
fn write_bytes(request: tauri::ipc::Request<'_>) -> Result<(), String> {
    let path = header(&request, "path").ok_or("missing path")?;
    fs::write(path, raw_body(&request)?).map_err(err)
}

#[tauri::command]
fn open_path(app: AppHandle, path: String) -> Result<(), String> {
    app.opener().open_path(path, None::<&str>).map_err(err)
}

// ---------- system ----------

#[tauri::command]
fn notify(app: AppHandle, title: String, body: String) -> Result<(), String> {
    app.notification().builder().title(title).body(body).show().map_err(err)
}

#[tauri::command]
fn get_autostart(app: AppHandle) -> bool {
    app.autolaunch().is_enabled().unwrap_or(false)
}

#[tauri::command]
fn set_autostart(app: AppHandle, on: bool) -> Result<bool, String> {
    let launcher = app.autolaunch();
    if on {
        launcher.enable().map_err(err)?;
    } else {
        launcher.disable().map_err(err)?;
    }
    launcher.is_enabled().map_err(err)
}

fn show_main_window(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
    }
}

fn quit_now(app: &AppHandle) {
    let _ = app.save_window_state(state_flags());
    app.exit(0);
    // if anything keeps the loop alive, leave anyway
    std::thread::spawn(|| {
        std::thread::sleep(std::time::Duration::from_millis(1500));
        std::process::exit(0);
    });
}

#[tauri::command]
async fn show_main(app: AppHandle) {
    show_main_window(&app);
}

#[tauri::command]
async fn hide_main(app: AppHandle) {
    let _ = app.save_window_state(state_flags());
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.hide();
    }
}

#[tauri::command]
async fn quit_app(app: AppHandle) {
    quit_now(&app);
}

#[tauri::command]
async fn toggle_fullscreen(app: AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let full = w.is_fullscreen().unwrap_or(false);
        let _ = w.set_fullscreen(!full);
    }
}

fn open_mini_window(app: &AppHandle) -> Result<(), String> {
    if let Some(w) = app.get_webview_window("mini") {
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(());
    }
    // first time: put it near the top-right corner of the main window, on the same monitor
    let (mut x, mut y) = (100.0, 100.0);
    if let Some(main) = app.get_webview_window("main") {
        if let (Ok(pos), Ok(size), Ok(scale)) = (main.outer_position(), main.outer_size(), main.scale_factor()) {
            x = (pos.x as f64 + size.width as f64) / scale - 340.0;
            y = pos.y as f64 / scale + 90.0;
        }
    }
    let w = WebviewWindowBuilder::new(app, "mini", WebviewUrl::App("mini.html".into()))
        .title("Taskromancer mini")
        .inner_size(300.0, 96.0)
        .position(x, y)
        .resizable(false)
        .decorations(false)
        .transparent(true)
        .shadow(false)
        .always_on_top(true)
        .skip_taskbar(true)
        .disable_drag_drop_handler()
        .build()
        .map_err(err)?;
    let _ = w.restore_state(state_flags());
    Ok(())
}

#[tauri::command]
async fn open_mini(app: AppHandle) -> Result<(), String> {
    open_mini_window(&app)
}

#[tauri::command]
async fn close_mini(app: AppHandle) {
    let _ = app.save_window_state(state_flags());
    if let Some(w) = app.get_webview_window("mini") {
        let _ = w.close();
    }
}

#[tauri::command]
async fn set_fullscreen(app: AppHandle, on: bool) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.set_fullscreen(on);
    }
}

/// A board in its own borderless window that can stay on top of other programs, like PureRef.
#[tauri::command]
async fn open_board_window(app: AppHandle, id: String) -> Result<(), String> {
    if let Some(w) = app.get_webview_window("board") {
        let _ = app.emit_to("board", "board-switch", id);
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(());
    }
    let script = format!("window.__BOARDWIN__ = {};", serde_json::to_string(&id).map_err(err)?);
    let w = WebviewWindowBuilder::new(&app, "board", WebviewUrl::App("index.html".into()))
        .title("Taskromancer board")
        .initialization_script(&script)
        .inner_size(720.0, 540.0)
        .min_inner_size(260.0, 200.0)
        .decorations(false)
        .transparent(true)
        .shadow(true)
        .always_on_top(true)
        .disable_drag_drop_handler()
        .build()
        .map_err(err)?;
    let _ = w.restore_state(state_flags());
    Ok(())
}

#[tauri::command]
async fn close_board_window(app: AppHandle) {
    let _ = app.save_window_state(state_flags());
    if let Some(w) = app.get_webview_window("board") {
        let _ = w.close();
    }
}

#[tauri::command]
async fn set_board_on_top(app: AppHandle, on: bool) {
    if let Some(w) = app.get_webview_window("board") {
        let _ = w.set_always_on_top(on);
    }
}

#[tauri::command]
async fn set_mini_on_top(app: AppHandle, on: bool) {
    if let Some(w) = app.get_webview_window("mini") {
        let _ = w.set_always_on_top(on);
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            show_main_window(app);
        }))
        .plugin(tauri_plugin_autostart::init(MacosLauncher::LaunchAgent, Some(vec!["--autostart"])))
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        // the Hall of Deeds window is left out: restoring it maximized when it is opened again hung the whole app (2.23.0)
        .plugin(tauri_plugin_window_state::Builder::default().with_state_flags(state_flags()).with_denylist(&["hall"]).build())
        .setup(|app| {
            let show = MenuItem::with_id(app, "show", "Show Taskromancer", true, None::<&str>)?;
            let mini = MenuItem::with_id(app, "mini", "Mini timer", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&show, &mini, &quit])?;
            let mut tray = TrayIconBuilder::with_id("main-tray")
                .tooltip("Taskromancer")
                .menu(&menu)
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "show" => show_main_window(app),
                    "mini" => {
                        // building a window inside a menu handler deadlocks on Windows (wry#583): do it off the main thread
                        let handle = app.clone();
                        tauri::async_runtime::spawn(async move {
                            let _ = open_mini_window(&handle);
                        });
                    }
                    "quit" => {
                        // let the page save first; leave anyway if it does not answer
                        let _ = app.emit("tray-quit", ());
                        let handle = app.clone();
                        std::thread::spawn(move || {
                            std::thread::sleep(std::time::Duration::from_millis(2500));
                            quit_now(&handle);
                        });
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click { button: MouseButton::Left, button_state: MouseButtonState::Up, .. } = event {
                        show_main_window(tray.app_handle());
                    }
                });
            if let Some(icon) = app.default_window_icon() {
                tray = tray.icon(icon.clone());
            }
            tray.build(app)?;

            // board pictures are shown straight from disk; when the data lives elsewhere, allow that folder too
            if let Ok(dir) = data_dir(app.handle()) {
                let _ = app.asset_protocol_scope().allow_directory(dir.join("boards"), true);
            }

            // started by Windows at login: open minimised instead of in the face
            if std::env::args().any(|a| a == "--autostart") {
                if let Some(w) = app.get_webview_window("main") {
                    let _ = w.minimize();
                }
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "main" {
                if let WindowEvent::CloseRequested { api, .. } = event {
                    api.prevent_close();
                    let _ = window.emit("close-requested", ());
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            load_state,
            save_state,
            reveal_data,
            data_location,
            move_data,
            forget_old_data,
            hall_dir,
            save_hall_image,
            move_hall_images,
            open_hall_window,
            gather_decks,
            read_text,
            file_mtime,
            pick_txt_files,
            pick_folder,
            save_dialog,
            random_image,
            open_path,
            notify,
            get_autostart,
            set_autostart,
            show_main,
            hide_main,
            quit_app,
            toggle_fullscreen,
            open_mini,
            close_mini,
            set_mini_on_top,
            pick_any_files,
            paths_exist,
            list_dir,
            reveal_path,
            check_update,
            install_update,
            open_url,
            board_dir,
            save_board_image,
            read_board_image,
            save_bytes_dialog,
            write_bytes,
            fetch_image,
            set_fullscreen,
            open_board_window,
            close_board_window,
            set_board_on_top,
            list_images,
            read_image,
            idle_secs,
            set_zoom,
            cloud_backup,
            copy_image_rgba,
            ref_init,
            ref_dirs,
            ref_online,
            ref_index,
            ref_scan,
            save_ref_thumb,
            save_ref_seen,
            ref_forget
        ])
        .run(tauri::generate_context!())
        .expect("error while running Taskromancer");
}
