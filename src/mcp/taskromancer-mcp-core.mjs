// Taskromancer MCP tools (the part that changes with each app version).
// taskromancer-mcp.mjs, the small server Claude starts, loads this file and loads it again when the app replaces it,
// so a new app version brings new tools without restarting Claude.
//
// Lets Claude (Claude Desktop, Claude Code) read your time, quests and notes,
// and, when you allow it in Taskromancer's settings, add quests, notes and time.
//
// No dependencies, only Node.js 18+. Claude starts it as:  node taskromancer-mcp.mjs
//
// How it talks to the app:
//   reading  -> it reads data.json in the data folder (%APPDATA%\com.taskromancer.app, or wherever
//               Settings -> Data folder moved it; location.json in the app folder says where), which the app keeps saved;
//   changing -> it drops a request into ...\mcp\inbox\, the running app carries it out (so undo,
//               backups and the screen stay right) and answers in ...\mcp\outbox\.
// Settings -> "Claude access" in the app decides: Off, Read only, or Read and change.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

export const VERSION = '2.6.0';
const argData = (() => { const i = process.argv.indexOf('--data'); return i > 0 ? process.argv[i + 1] : null; })();
const HERE = path.dirname(fileURLToPath(import.meta.url));
const APP_DIR = path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'com.taskromancer.app');
// the app's folder holds location.json when the data was moved to another folder; read on every call, so a move
// made while Claude is running is followed at once
const pointed = dir => { try { const l = JSON.parse(fs.readFileSync(path.join(dir, 'location.json'), 'utf8').replace(/^\uFEFF/, '')); return l.dir || dir; } catch { return null; } };
const dataDir = () => argData || process.env.TASKROMANCER_DATA || pointed(HERE) ||
  (fs.existsSync(path.join(HERE, 'data.json')) ? HERE : null) ||   // the app puts this file next to its data
  pointed(APP_DIR) || APP_DIR;
const DATA_FILE = () => path.join(dataDir(), 'data.json');
const INBOX = () => path.join(dataDir(), 'mcp', 'inbox');
const OUTBOX = () => path.join(dataDir(), 'mcp', 'outbox');

// ---------- data ----------
function load() {
  let raw;
  const file = DATA_FILE();
  try { raw = fs.readFileSync(file, 'utf8'); }
  catch { throw new Error(`Taskromancer data not found at ${file}. Open the Taskromancer desktop app once so it saves its data.`); }
  const s = JSON.parse(raw.replace(/^﻿/, ''));
  for (const k of ['projects', 'quests', 'notes', 'cats', 'pcats', 'log', 'pending', 'goals']) if (!Array.isArray(s[k])) s[k] = [];
  s.ui ||= {}; s.quests.forEach(q => { q.days ||= {}; });
  s.alm ||= {}; for (const k of ['events', 'cats', 'cals']) if (!Array.isArray(s.alm[k])) s.alm[k] = [];
  s.rnd ||= {}; for (const k of ['decks', 'formulas']) if (!Array.isArray(s.rnd[k])) s.rnd[k] = [];
  return s;
}
const access = s => s.ui?.mcp || 'read';                 // 'off' | 'read' | 'write'
function mustRead(s) { if (access(s) === 'off') throw new Error('Claude access is turned off in Taskromancer (Settings -> Claude access).'); }

const pad = n => String(n).padStart(2, '0');
const isoDay = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const dayAt = iso => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); };
const addDays = (iso, n) => { const t = dayAt(iso); t.setDate(t.getDate() + n); return isoDay(t); };
const monday = iso => { const t = dayAt(iso); t.setDate(t.getDate() - ((t.getDay() + 6) % 7)); return isoDay(t); };
const fmt = ms => { const m = Math.round(ms / 60000), h = Math.floor(m / 60); return h ? `${h}h ${pad(m % 60)}m` : `${m}m`; };
const hours = ms => Math.round(ms / 36e3) / 100;

// "today", "yesterday", "this_week", "last_week", "this_month", "last_month", "this_year", or YYYY-MM-DD
function range(from, to) {
  const td = isoDay(), named = {
    today: [td, td], yesterday: [addDays(td, -1), addDays(td, -1)],
    this_week: [monday(td), addDays(monday(td), 6)], last_week: [addDays(monday(td), -7), addDays(monday(td), -1)],
  };
  const month = off => { const t = dayAt(td); t.setDate(1); t.setMonth(t.getMonth() + off); const a = isoDay(t); t.setMonth(t.getMonth() + 1); t.setDate(0); return [a, isoDay(t)]; };
  named.this_month = month(0); named.last_month = month(-1);
  named.this_year = [`${td.slice(0, 4)}-01-01`, `${td.slice(0, 4)}-12-31`];
  if (from && named[from]) return named[from];
  const ok = x => /^\d{4}-\d{2}-\d{2}$/.test(x || '');
  if (!from) return named.today;
  if (!ok(from)) throw new Error(`Unknown date "${from}". Use YYYY-MM-DD or one of: ${Object.keys(named).join(', ')}.`);
  if (to && !ok(to)) throw new Error(`Unknown date "${to}". Use YYYY-MM-DD.`);
  return [from, to || from];
}

const catOf = (s, p) => s.pcats.find(c => c.id === p?.pcat) || null;
const catName = c => c ? c.name : 'No category';
function findProject(s, ref) {
  if (!ref) return null; const r = String(ref).trim().toLowerCase();
  return s.projects.find(p => p.id === ref) || s.projects.find(p => p.name.toLowerCase() === r) || s.projects.find(p => p.name.toLowerCase().includes(r)) || null;
}

const htmlText = h => String(h || '').replace(/<span class="cb"[^>]*data-on="1"[^>]*><\/span>/g, '[x] ').replace(/<span class="cb"[^>]*><\/span>/g, '[ ] ')
  .replace(/<br\s*\/?>/gi, '\n').replace(/<\/(div|p|li|h\d)>/gi, '\n').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/\n{3,}/g, '\n\n').trim();
const findQuest = (s, ref, proj) => { const r = String(ref || '').trim(), rl = r.toLowerCase(), p = proj ? findProject(s, proj) : null; const pool = s.quests.filter(q => !p || q.projectId === p.id);
  return s.quests.find(q => q.id === r) || pool.find(q => q.title.toLowerCase() === rl) || pool.find(q => q.title.toLowerCase().includes(rl)) || null; };
const findGoal = (s, ref) => { const r = String(ref || '').trim(), rl = r.toLowerCase(); return s.goals.find(g => g.id === r) || s.goals.find(g => (g.title || '').toLowerCase() === rl) || s.goals.find(g => (g.title || '').toLowerCase().includes(rl)) || null; };
const linkOut = l => l.u ? { title: l.t || undefined, url: l.u } : { title: l.label, path: l.path || l.rel, kind: l.kind };

// ---------- read tools ----------
// the week plan (Campaigns tab): hours planned per project for a week vs time given to its quests that week
function weekPlan(s, a) {
  const td = isoDay(), ref = !a.week || a.week === 'this_week' ? td : a.week === 'last_week' ? addDays(td, -7) : a.week === 'next_week' ? addDays(td, 7) : a.week;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(ref)) throw new Error(`Unknown week "${a.week}". Use this_week, last_week, next_week or any day YYYY-MM-DD of that week.`);
  const mon = monday(ref), end = addDays(mon, 6), plan = (s.wplan || {})[mon] || {}, spent = {};
  for (const q of s.quests) for (const [d, ms] of Object.entries(q.days)) if (d >= mon && d <= end) spent[q.projectId] = (spent[q.projectId] || 0) + ms;
  const name = pid => s.projects.find(p => p.id === pid)?.name;
  const planned = Object.entries(plan).filter(([pid]) => name(pid)).map(([pid, min]) => { const pm = min * 60000, sp = spent[pid] || 0;
    return { project: name(pid), planned: fmt(pm), planned_hours: hours(pm), spent: fmt(sp), spent_hours: hours(sp), left: pm > sp ? fmt(pm - sp) : '0m', over: sp > pm ? fmt(sp - pm) : '0m' }; });
  const skip = new Set(Array.isArray(s.wpSkip) ? s.wpSkip : ['personal']), counts = pid => { const p = s.projects.find(x => x.id === pid); return !skip.has(catOf(s, p) ? p.pcat : ''); };
  const outside = Object.entries(spent).filter(([pid, ms]) => !(pid in plan) && name(pid) && ms >= 60000 && counts(pid)).sort((x, y) => y[1] - x[1]).map(([pid, ms]) => ({ project: name(pid), spent: fmt(ms), spent_hours: hours(ms) }));
  const sum = (arr, f) => arr.reduce((x, r) => x + f(r), 0);
  const pl = sum(Object.entries(plan).filter(([pid]) => name(pid)), ([, m]) => m * 60000), on = sum(Object.keys(plan), pid => spent[pid] || 0), off = sum(outside, r => spent[s.projects.find(p => p.name === r.project).id]);
  return { week: `${mon} – ${end}`, planned_total: fmt(pl), on_plan: fmt(on), outside_plan: fmt(off), total: fmt(on + off), planned, outside_the_plan: outside,
    not_counted_categories: [...skip].map(k => k ? (s.pcats.find(c => c.id === k)?.name || k) : 'No category'),
    note: 'Projects in not_counted_categories are left out of outside_the_plan unless planned. The plan is separate from quest estimates. Time counts when it is given to a quest of the project (harvested time not yet given to quests is not counted).' };
}
function timeSummary(s, a) {
  const [from, to] = range(a.from, a.to), inR = d => d >= from && d <= to;
  const byProj = new Map(), byQuest = new Map(), byDay = new Map(); let total = 0;
  for (const q of s.quests) for (const [d, ms] of Object.entries(q.days)) {
    if (!inR(d) || !ms) continue;
    const p = s.projects.find(x => x.id === q.projectId); if (!p) continue;
    if (a.category && catName(catOf(s, p)).toLowerCase() !== String(a.category).toLowerCase()) continue;
    total += ms; byProj.set(p.id, (byProj.get(p.id) || 0) + ms); byDay.set(d, (byDay.get(d) || 0) + ms);
    const top = q.parentId ? s.quests.find(x => x.id === q.parentId) || q : q; byQuest.set(top.id, (byQuest.get(top.id) || 0) + ms);
  }
  const cats = new Map(); for (const [pid, ms] of byProj) { const c = catName(catOf(s, s.projects.find(p => p.id === pid))); cats.set(c, (cats.get(c) || 0) + ms); }
  const projects = [...byProj].sort((x, y) => y[1] - x[1]).map(([pid, ms]) => { const p = s.projects.find(x => x.id === pid);
    return { project: p.name, category: catName(catOf(s, p)), time: fmt(ms), hours: hours(ms),
      quests: s.quests.filter(q => q.projectId === pid && !q.parentId && byQuest.get(q.id)).sort((x, y) => byQuest.get(y.id) - byQuest.get(x.id)).map(q => ({ id: q.id, quest: q.title, time: fmt(byQuest.get(q.id)), hours: hours(byQuest.get(q.id)), done: !!q.done })) }; });
  return { from, to, total: fmt(total), total_hours: hours(total),
    by_category: [...cats].sort((x, y) => y[1] - x[1]).map(([c, ms]) => ({ category: c, time: fmt(ms), hours: hours(ms), share: total ? Math.round(ms / total * 100) + '%' : '0%' })),
    by_project: projects, by_day: [...byDay].sort().map(([d, ms]) => ({ day: d, time: fmt(ms), hours: hours(ms) })) };
}
function listProjects(s, a) {
  const only = a.project ? findProject(s, a.project) : null; if (a.project && !only) throw new Error(`No project "${a.project}".`);
  return s.projects.filter(p => (only ? p === only : (a.include_frozen || !p.frozen))).map(p => {
    const qs = s.quests.filter(q => q.projectId === p.id && !q.parentId && (a.include_done || !q.done) && (a.include_frozen || !q.frozen));
    const spent = q => Object.values(q.days).reduce((x, y) => x + y, 0) + s.quests.filter(c => c.parentId === q.id).reduce((x, c) => x + spent(c), 0);
    return { id: p.id, project: p.name, category: catName(catOf(s, p)), frozen: !!p.frozen, links: (p.links || []).length ? p.links.map(linkOut) : undefined,
      quests: qs.map(q => ({ id: q.id, quest: q.title, done: !!q.done, spent: fmt(spent(q)), estimate: q.est ? fmt(q.est * 60000) : null, jira: q.jira || undefined,
        objectives: s.quests.filter(c => c.parentId === q.id).map(c => ({ id: c.id, title: c.title, done: !!c.done })) })) };
  });
}
function timeLog(s, a) {
  const [d] = range(a.day || 'today'); const t = ts => { const x = new Date(ts); return `${pad(x.getHours())}:${pad(x.getMinutes())}`; };
  return { day: d, entries: s.log.filter(x => x.d === d).sort((x, y) => (x.s || 0) - (y.s || 0)).map(x => { const q = s.quests.find(z => z.id === x.q), p = q && s.projects.find(z => z.id === q.projectId);
    return { quest: q?.title || '(deleted quest)', project: p?.name, from: x.s ? t(x.s) : null, to: x.s ? t(x.e || x.s + x.ms) : null, time: fmt(x.ms), source: x.src }; }) };
}
// notes: search gives a short preview of each; read_note gives the whole text (in parts for very long notes)
const PREVIEW = 600;
const stamp = t => t ? new Date(t).toISOString().slice(0, 16).replace('T', ' ') : null;
const noteTitle = n => ((n.text || '').split('\n').find(l => l.trim()) || '').trim().slice(0, 120);
const linkedTo = (s, n) => (n.refs || []).map(id => { const p = s.projects.find(x => x.id === id); if (p) return { project: p.name };
  const g = s.goals.find(x => x.id === id); return g ? { campaign: g.title || g.name || '(campaign)' } : null; }).filter(Boolean);
const noteHead = (s, n) => ({ id: n.id, title: noteTitle(n), category: s.cats.find(c => c.id === n.cat)?.name || null, pinned: !!n.pinned,
  linked: linkedTo(s, n), created: stamp(n.createdAt), updated: stamp(n.updatedAt), length: (n.text || '').length });
const unent = t => t.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ');
function noteLinks(html) {
  const out = [], seen = new Set(); for (const m of String(html || '').matchAll(/<a\b[^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/gi)) {
    const url = unent(m[1]); if (/^(data|javascript|tr-img):/i.test(url) || seen.has(url)) continue; seen.add(url);
    out.push({ text: unent(m[2].replace(/<[^>]+>/g, '')).trim().slice(0, 200), url }); } return out; }
function findNote(s, ref) {
  const r = String(ref || '').trim(), rl = r.toLowerCase(); if (!r) throw new Error('Give a note id (from search_notes) or words from its title.');
  const n = s.notes.find(x => x.id === r) || s.notes.find(x => noteTitle(x).toLowerCase() === rl) || s.notes.find(x => noteTitle(x).toLowerCase().includes(rl)) || s.notes.find(x => (x.text || '').toLowerCase().includes(rl));
  if (!n) throw new Error(`No note "${r}". Use search_notes to find its id.`); return n; }
function searchNotes(s, a) {
  const words = String(a.query || '').toLowerCase().split(/\s+/).filter(Boolean), lim = Math.min(50, a.limit || 15);
  const link = a.linked ? String(a.linked).toLowerCase() : '';
  const found = s.notes.filter(n => { const t = (n.text || '').toLowerCase(); if (!words.every(w => t.includes(w))) return false;
      if (link && !linkedTo(s, n).some(l => String(l.project || l.campaign).toLowerCase().includes(link))) return false;
      if (a.category && (s.cats.find(c => c.id === n.cat)?.name || '').toLowerCase() !== String(a.category).toLowerCase()) return false; return true; })
    .sort((x, y) => (y.pinned - x.pinned) || (y.updatedAt || 0) - (x.updatedAt || 0));
  return { found: found.length, shown: Math.min(lim, found.length), tip: 'Previews are short. Call read_note with a note id to get its full text and links.',
    notes: found.slice(0, lim).map(n => { const t = n.text || ''; let i = 0;
      if (words.length) { const j = t.toLowerCase().indexOf(words[0]); if (j > PREVIEW - 100) i = Math.max(0, j - 150); }
      return { ...noteHead(s, n), preview: (i ? '…' : '') + t.slice(i, i + PREVIEW) + (t.length > i + PREVIEW ? '…' : '') }; }) };
}
function readNote(s, a) {
  const n = findNote(s, a.id || a.note), t = n.text || '', off = Math.max(0, Math.floor(+a.offset || 0)), max = Math.min(200000, Math.max(1000, Math.floor(+a.max_chars || 100000)));
  const part = t.slice(off, off + max), next = off + part.length < t.length ? off + part.length : null;
  const pics = (String(n.html || '').match(/<img\b/gi) || []).length;
  return { ...noteHead(s, n), offset: off, text: part, next_offset: next, ...(next != null ? { more: `The note goes on: call read_note again with offset ${next}.` } : {}),
    links: noteLinks(n.html), pictures: pics || undefined };
}
function getQuest(s, a) {
  const q = findQuest(s, a.quest, a.project); if (!q) throw new Error(`No quest "${a.quest}".`); const p = s.projects.find(x => x.id === q.projectId);
  const kidsOf = x => s.quests.filter(c => c.parentId === x.id), own = x => Object.values(x.days).reduce((m, v) => m + v, 0), total = x => own(x) + kidsOf(x).reduce((m, c) => m + total(c), 0);
  const days = {}; [q, ...kidsOf(q)].forEach(x => Object.entries(x.days).forEach(([d, ms]) => { days[d] = (days[d] || 0) + ms; }));
  return { id: q.id, quest: q.title, project: p?.name, parent: q.parentId ? s.quests.find(x => x.id === q.parentId)?.title : undefined, done: !!q.done, frozen: !!q.frozen, focus: s.focus === q.id,
    estimate: q.est ? fmt(q.est * 60000) : null, spent: fmt(total(q)), jira: q.jira || undefined, note: htmlText(q.note) || undefined, links: (q.links || []).length ? q.links.map(linkOut) : undefined,
    objectives: kidsOf(q).map(c => ({ id: c.id, title: c.title, done: !!c.done, spent: fmt(total(c)) })),
    recent_days: Object.entries(days).sort((x, y) => x[0] < y[0] ? 1 : -1).slice(0, 14).map(([d, ms]) => ({ day: d, time: fmt(ms) })),
    campaigns: s.goals.filter(g => g.items?.some(i => i.questId === q.id)).map(g => g.title) };
}
function listCampaigns(s, a) {
  const td = isoDay(), only = a.campaign ? findGoal(s, a.campaign) : null; if (a.campaign && !only) throw new Error(`No campaign "${a.campaign}".`);
  return s.goals.filter(g => only ? g === only : (a.include_finished || !(g.items?.length && g.items.every(i => i.done)) && (g.deadline || '') >= addDays(td, -30))).map(g => {
    const items = g.items || [], done = items.filter(i => i.done).length, left = g.deadline ? Math.round((dayAt(g.deadline) - dayAt(td)) / 864e5) : null;
    return { id: g.id, campaign: g.title, icon: g.icon, deadline: g.deadline, started: g.start ? isoDay(new Date(g.start)) : null, days_left: left, progress: items.length ? `${done}/${items.length}` : 'no steps',
      category: s.pcats.find(c => c.id === g.pcat)?.name || null, project: g.projectId ? s.projects.find(p => p.id === g.projectId)?.name : undefined,
      steps: items.map(i => ({ id: i.id, step: i.t, done: !!i.done })), links: (g.links || []).length ? g.links.map(linkOut) : undefined,
      notes: s.notes.filter(n => (n.refs || []).includes(g.id)).map(n => ({ id: n.id, title: noteTitle(n) })) }; });
}
function noteCategories(s) { return s.cats.map(c => ({ id: c.id, name: c.name, emoji: c.emoji, notes: s.notes.filter(n => n.cat === c.id).length })).concat([{ id: null, name: 'No category', notes: s.notes.filter(n => !s.cats.some(c => c.id === n.cat)).length }]); }

// calendar: the same repeat rules as the app (almOcc)
const pad2 = pad, monthDaysOf = m => { const [y, mo] = m.split('-').map(Number); return new Date(y, mo, 0).getDate(); };
const daysBetween = (a, b) => Math.round((dayAt(b) - dayAt(a)) / 864e5);
const addMonths = (iso, k) => { const [y, m, d] = iso.split('-').map(Number); const t = new Date(y, m - 1 + k, 1), mm = `${t.getFullYear()}-${pad2(t.getMonth() + 1)}`; return `${mm}-${pad2(Math.min(d, monthDaysOf(mm)))}`; };
function evNorm(e) { e.dur = Object.assign({ n: 1, u: e.time ? 'h' : 'd' }, e.dur || {}); e.rep = Object.assign({ k: 'none', n: 1, until: '' }, e.rep || {}); e.skip ||= []; return e; }
function evSpan(e, start) { const u = e.dur.u, n = e.dur.n; if (u === 'd') return n; if (u === 'mo') return Math.max(1, daysBetween(start, addMonths(start, n)));
  if (!e.time) return 1; const [h, mi] = e.time.split(':').map(Number); return Math.max(1, Math.ceil((h * 60 + mi + (u === 'h' ? n * 60 : n)) / 1440)); }
const wdOf = iso => new Date(dayAt(iso)).getDay(), evFloats = e => !!e.rep.on && (e.rep.k === 'month' || e.rep.k === 'year');
const evNth = e => e.rep.on === 'last' || +e.date.slice(8) > 28 ? 5 : Math.ceil(+e.date.slice(8) / 7);
function nthDay(ym, nth, wd) { const n = monthDaysOf(ym), d = nth === 5 ? n - (wdOf(`${ym}-${pad2(n)}`) - wd + 7) % 7 : 1 + (wd - wdOf(ym + '-01') + 7) % 7 + (nth - 1) * 7; return `${ym}-${pad2(d)}`; }
function evOcc(e, from, to) { const out = [], r = e.rep, sp0 = evSpan(e, e.date);
  if (r.k === 'none') { if (e.date <= to && addDays(e.date, sp0 - 1) >= from && !e.skip.includes(e.date)) out.push(e.date); return out; }
  const daily = r.k === 'day' || r.k === 'week', step = (r.k === 'day' ? 1 : r.k === 'week' ? 7 : r.k === 'month' ? 1 : 12) * r.n; let i = 0;
  if (daily) { const gap = daysBetween(e.date, from) - sp0; if (gap > 0) i = Math.floor(gap / step); }
  else { const [y0, m0] = e.date.split('-').map(Number), [y1, m1] = from.split('-').map(Number), gm = (y1 - y0) * 12 + (m1 - m0) - Math.ceil(sp0 / 28) - 1; if (gm > 0) i = Math.floor(gm / step); }
  for (let k = 0; k < 3000; k++, i++) { const d = daily ? addDays(e.date, i * step) : evFloats(e) ? nthDay(addMonths(e.date.slice(0, 7) + '-01', i * step).slice(0, 7), evNth(e), wdOf(e.date)) : addMonths(e.date, i * step);
    if (d > to || (r.until && d > r.until)) break; if (d < e.date || e.skip.includes(d)) continue; if (addDays(d, evSpan(e, d) - 1) >= from) out.push(d); }
  return out; }
function listEvents(s, a) {
  let from, to; if (a.from && !a.to && /^\d{4}-\d{2}-\d{2}$/.test(a.from)) { from = a.from; to = addDays(a.from, 30); } else if (a.from) [from, to] = range(a.from, a.to); else { from = isoDay(); to = addDays(from, 30); }
  const q = String(a.query || '').toLowerCase(), cat = a.category ? String(a.category).toLowerCase() : '';
  const cats = s.alm.cats, cals = s.alm.cals, out = [];
  for (const e0 of s.alm.events) { const e = evNorm({ ...e0 }); if (!e.title && !e.html) continue;
    const cn = cats.find(c => c.id === e.cat)?.name || ''; if (cat && !cn.toLowerCase().includes(cat)) continue;
    if (q && !(e.title.toLowerCase().includes(q) || htmlText(e.html).toLowerCase().includes(q))) continue;
    for (const d of evOcc(e, from, to)) out.push({ date: d, time: e.time || null, title: e.title, emoji: e.emoji || cats.find(c => c.id === e.cat)?.emoji || undefined, category: cn || null,
      duration: `${e.dur.n}${e.dur.u}`, repeats: e.rep.k === 'none' ? undefined : `every ${e.rep.n} ${e.rep.k}${evFloats(e) ? ` on the ${['1st', '2nd', '3rd', '4th', 'last'][evNth(e) - 1]} ${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][wdOf(e.date)]}` : ''}`, calendar: cals.find(c => c.id === e.cal)?.name || 'private', notes: htmlText(e.html) || undefined, id: e.id }); }
  out.sort((x, y) => (x.date + (x.time || '')) < (y.date + (y.time || '')) ? -1 : 1);
  return { from, to, events: out.slice(0, Math.min(500, a.limit || 200)), more: out.length > (a.limit || 200) ? out.length - (a.limit || 200) : undefined,
    also_shown_in_app: 'The app calendar also shows campaign deadlines and budget payments; use list_campaigns for deadlines.' };
}
function calendarInfo(s) { return { categories: s.alm.cats.map(c => ({ id: c.id, name: c.name, emoji: c.emoji })), shared_calendars: s.alm.cals.map(c => ({ id: c.id, name: c.name, emoji: c.emoji })) }; }
function randomizer(s, a) {
  const r = s.rnd, deckOf = id => r.decks.find(d => d.id === id);
  const slotName = sl => sl.label || (sl.kind === 'img' ? 'Images' : sl.kind === 'emo' ? (sl.cat || 'Emoji') : deckOf(sl.deck)?.name || '(missing deck)');
  return { current_formula: r.formulas.find(f => f.id === r.curFormula)?.name || null,
    settings: { fresh_draws: r.fresh !== false, more_often_never: r.weights !== false, no_shared_words: r.noOverlap !== false },
    syntax: 'Inside a deck item: {Deck name} = a random item of that deck (nested up to 6 levels); {A|B} = deck A, or deck B when there is no A; (a|b|c) = one of the choices; {=Slot} = what another slot of the same roll got (e.g. {Names: {=Race}} picks from the deck "Names: Dwarf" when Race got Dwarf; slots are rolled in the order they need); {3d6}, {d20+2}, {4d6kh3} = dice; {18-60} = a whole number. Formula templates: {Slot} places, [optional part], several lines make a card (a line whose places are all empty is left out). Add-ons (module formulas) roll together with the formula they are switched on for and can use its slots.',
    groups: [...new Set(r.formulas.map(f => f.group).filter(Boolean))],
    formulas: r.formulas.filter(f => !a.group || (f.group || '').toLowerCase() === String(a.group).toLowerCase()).map(f => ({ id: f.id, formula: f.name, emoji: f.emoji, group: f.group || undefined,
      add_on: f.module ? (f.modFor ? `under "${f.modFor}"` : 'under every formula') : undefined, add_ons_on: (f.mods || []).map(id => r.formulas.find(x => x.id === id)?.name).filter(Boolean), daily: f.module ? undefined : f.daily !== false,
      template: f.template || undefined, slots: f.slots.map(sl => ({ slot: slotName(sl), kind: sl.kind, deck: sl.kind === 'deck' ? deckOf(sl.deck)?.name : undefined, amount: sl.amount ?? 1 })),
      last_result: f.id === r.curFormula ? f.slots.map(sl => ({ slot: slotName(sl), picked: (r.results?.[sl.id] || []).map(t => t.t) })) : undefined })),
    decks: r.decks.filter(d => !a.deck || d.name.toLowerCase().includes(String(a.deck).toLowerCase()) || d.id === a.deck).map(d => ({ id: d.id, deck: d.name, group: d.group || undefined, size: d.items.length, from_file: d.path || undefined,
      more_often: Object.keys(d.w || {}).filter(k => d.w[k] > 1).length ? Object.keys(d.w).filter(k => d.w[k] > 1) : undefined,
      never: Object.keys(d.w || {}).filter(k => d.w[k] === 0).length ? Object.keys(d.w).filter(k => d.w[k] === 0) : undefined,
      uses: (() => { const u = new Set(); d.items.forEach(t => { for (const m of String(t).matchAll(/\{([^{}]+)\}/g)) u.add(m[1].trim()); }); return u.size ? [...u] : undefined; })(),
      items: a.deck || a.with_items ? d.items : d.items.slice(0, 12).concat(d.items.length > 12 ? [`… ${d.items.length - 12} more (pass deck to see all)`] : []) })) };
}
// dice, worked out here (no app needed): 2d6 + 1d20 + 3, 4d6kh3, 2d20kl1
function rollDice(a) {
  const exprs = (Array.isArray(a.dice) ? a.dice : [a.dice]).map(x => String(x || '').trim()).filter(Boolean); if (!exprs.length) throw new Error('Pass dice, e.g. "2d6+3" or "4d6kh3".');
  const times = Math.max(1, Math.min(20, Math.round(+a.times || 1))), adv = a.advantage ? 'adv' : a.disadvantage ? 'dis' : '';
  const one = expr => { const s = expr.replace(/\s+/g, '').toLowerCase(), re = /([+-]?)(?:(\d*)d(\d+)(?:(kh|kl)(\d+))?|(\d+))/y; let pos = 0, total = 0; const parts = [];
    while (pos < s.length) { re.lastIndex = pos; const m = re.exec(s); if (!m || !m[0] || (!m[1] && parts.length)) throw new Error(`Can't read "${expr}"`); pos = re.lastIndex; const sign = m[1] === '-' ? -1 : 1;
      if (m[3] == null) { total += sign * +m[6]; parts.push(`${sign < 0 ? '-' : '+'}${m[6]}`); continue; }
      let n = +(m[2] || 1), sd = +m[3], keep = m[4] || '', k = +(m[5] || 0); if (n < 1 || n > 100 || sd < 2 || sd > 1000) throw new Error(`Can't roll "${m[0]}"`);
      if (adv && sd === 20 && n === 1 && !keep) { n = 2; keep = adv === 'adv' ? 'kh' : 'kl'; k = 1; }
      const v = Array.from({ length: n }, () => 1 + Math.floor(Math.random() * sd)); let kept = v.map(() => true);
      if (keep && k > 0 && k < n) { const ord = v.map((x, i) => i).sort((x, y) => keep === 'kh' ? v[y] - v[x] : v[x] - v[y]); kept = v.map(() => false); ord.slice(0, k).forEach(i => kept[i] = true); }
      const sum = v.reduce((t, x, i) => t + (kept[i] ? x : 0), 0); total += sign * sum;
      parts.push({ dice: `${sign < 0 ? '-' : ''}${n}d${sd}${keep ? keep + k : ''}`, rolled: v, dropped: v.filter((x, i) => !kept[i]).length ? v.filter((x, i) => !kept[i]) : undefined, sum: sign * sum,
        natural_20: sd === 20 ? v.filter((x, i) => kept[i] && x === 20).length || undefined : undefined, natural_1: sd === 20 ? v.filter((x, i) => kept[i] && x === 1).length || undefined : undefined }); }
    return { dice: expr, total, parts }; };
  const out = []; for (const e of exprs) for (let i = 0; i < times; i++) out.push(one(e)); return out.length === 1 ? out[0] : { rolls: out };
}
function timerStatus(s) {
  const t = s.timer || {}, el = (t.acc || 0) + (t.state === 'running' && t.runStart ? Date.now() - t.runStart : 0);
  const f = s.focus && s.quests.find(q => q.id === s.focus);
  const r = s.sess?.run || {}, c = s.sess?.cfg || {}; const hm = ms => { const x = new Date(ms); return `${pad(x.getHours())}:${pad(x.getMinutes())}`; };
  return { state: t.state || 'idle', elapsed: fmt(el), focus_quest: f?.title || null, harvested_not_allocated: fmt(s.pending.reduce((a, c) => a + (c.ms || 0), 0)),
    harvested_parts: s.pending.map(c => ({ chunk: c.id, day: c.day, from: c.start ? hm(c.start) : null, to: c.end ? hm(c.end) : null, time: fmt(c.ms) })),
    session: r.phase && r.phase !== 'idle' ? { phase: r.phase, state: r.state, round: r.round, rounds: c.rounds } : { phase: 'idle', settings: { work: c.work, brk: c.brk, rounds: c.rounds } },
    note: 'Read from the last save; the app saves within a second of any change.' };
}

// ---------- changes, carried out by the running app ----------
async function viaApp(op, args) {
  const s = load(); mustRead(s);
  if (access(s) !== 'write') throw new Error('Taskromancer allows reading only. To let Claude add quests, notes or time, open Settings -> Claude access -> "Read and change".');
  const inbox = INBOX(), outbox = OUTBOX(); fs.mkdirSync(inbox, { recursive: true }); fs.mkdirSync(outbox, { recursive: true });
  const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 8), inF = path.join(inbox, id + '.json'), outF = path.join(outbox, id + '.json');
  fs.writeFileSync(inF + '.tmp', JSON.stringify({ id, op, args, at: Date.now() })); fs.renameSync(inF + '.tmp', inF);
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 250));
    if (fs.existsSync(outF)) { let res; try { res = JSON.parse(fs.readFileSync(outF, 'utf8')); } catch { continue; }
      try { fs.unlinkSync(outF); } catch {} try { fs.unlinkSync(inF); } catch {}
      if (!res.ok) throw new Error(res.error || 'Taskromancer could not do that.'); return res.result; }
  }
  try { fs.unlinkSync(inF); } catch {}
  throw new Error('Taskromancer did not answer. Make sure the desktop app is running (it can be in the tray).');
}

// ---------- MCP ----------
const str = (d) => ({ type: 'string', description: d });
const W = ' (needs "Read and change").';
export const TOOLS = [
  { name: 'time_summary', description: 'Time tracked in Taskromancer for a day or period: total, per project category (Work, Personal…), per project with its quests, and per day. Use for daily/weekly/monthly reports.',
    inputSchema: { type: 'object', properties: { from: str('Start: YYYY-MM-DD or today, yesterday, this_week, last_week, this_month, last_month, this_year. Default today.'), to: str('End day YYYY-MM-DD (only with a date in "from").'), category: str('Only count projects in this category, e.g. "Work".') } }, read: true, run: (s, a) => timeSummary(s, a) },
  { name: 'week_plan', description: 'The week plan (top of the Campaigns tab): hours planned per project for a week, time actually given to each that week, what is left or over, and projects that took time outside the plan.',
    inputSchema: { type: 'object', properties: { week: str('this_week (default), last_week, next_week, or any day YYYY-MM-DD of the week.') } }, read: true, run: (s, a) => weekPlan(s, a) },
  { name: 'list_projects', description: 'Projects with their category, links and quests (ids, done, time spent, estimate, objectives). Use the ids with the other tools.',
    inputSchema: { type: 'object', properties: { project: str('Only this project (name or id).'), include_done: { type: 'boolean' }, include_frozen: { type: 'boolean' } } }, read: true, run: (s, a) => listProjects(s, a) },
  { name: 'get_quest', description: 'Everything about one quest: note, estimate, time spent (total and recent days), objectives, links, campaigns it belongs to.',
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, helps when titles repeat.') } }, read: true, run: (s, a) => getQuest(s, a) },
  { name: 'list_campaigns', description: 'Campaigns (goals with a deadline): steps and their progress, days left, category, links, linked notes. Finished and long-past ones are hidden unless include_finished.',
    inputSchema: { type: 'object', properties: { campaign: str('Only this campaign (title or id).'), include_finished: { type: 'boolean' } } }, read: true, run: (s, a) => listCampaigns(s, a) },
  { name: 'note_categories', description: 'The note categories and how many notes each has.', inputSchema: { type: 'object', properties: {} }, read: true, run: s => noteCategories(s) },
  { name: 'list_events', description: 'Calendar (Almanac) events in a period, repeating ones expanded into dates. Default: the next 30 days.',
    inputSchema: { type: 'object', properties: { from: str('YYYY-MM-DD or today, this_week, next… (as in time_summary). Default today.'), to: str('End day YYYY-MM-DD; default 30 days after from.'), query: str('Words in the title or notes.'), category: str('Calendar category, e.g. Birthdays.'), limit: { type: 'number' } } }, read: true, run: (s, a) => listEvents(s, a) },
  { name: 'calendar_categories', description: 'Calendar categories (Birthdays, Events, Work…) and shared calendars, for add_event.', inputSchema: { type: 'object', properties: {} }, read: true, run: s => calendarInfo(s) },
  { name: 'randomizer', description: 'Randomizer formulas (their slots and sentence template, the last roll of the current one), settings, and decks with their items. A deck item can hold {Other deck} (filled with a random item of that deck) and (a|b|c) (one of the choices), so small decks build whole phrases. Items marked more_often come up about twice as often, never ones not at all.',
    inputSchema: { type: 'object', properties: { deck: str('Show all items of this deck.'), group: str('Only formulas of this group.'), with_items: { type: 'boolean', description: 'All items of every deck.' } } }, read: true, run: (s, a) => randomizer(s, a) },
  { name: 'roll_dice', description: 'Roll dice, e.g. "2d6+1d20+3", "4d6kh3" (keep highest 3), "2d20kl1". Gives every die, dropped ones, sums, natural 20s / 1s and the total. Nothing in the app changes.',
    inputSchema: { type: 'object', required: ['dice'], properties: { dice: { description: 'A dice formula, or a list of them.', anyOf: [{ type: 'string' }, { type: 'array', items: { type: 'string' } }] }, times: { type: 'number', description: 'Roll it this many times (1-20), e.g. 6 for ability scores.' },
      advantage: { type: 'boolean', description: 'Each single d20 is rolled twice, the higher counts.' }, disadvantage: { type: 'boolean' } } }, read: true, run: (s, a) => rollDice(a) },
  { name: 'time_log', description: 'Every time entry of one day with start/end times, quest and project.',
    inputSchema: { type: 'object', properties: { day: str('YYYY-MM-DD, today or yesterday. Default today.') } }, read: true, run: (s, a) => timeLog(s, a) },
  { name: 'search_notes', description: 'Find Taskromancer notes: every word of the query must appear (empty query = latest notes). Gives ids, titles, category, linked projects/campaigns and a short preview; use read_note for the full text.',
    inputSchema: { type: 'object', properties: { query: str('Words to look for.'), category: str('Only notes in this note category.'), linked: str('Only notes linked to this project or campaign (name or part of it).'), limit: { type: 'number', description: 'Up to 50, default 15.' } } }, read: true, run: (s, a) => searchNotes(s, a) },
  { name: 'read_note', description: 'The full text of one Taskromancer note, with its links (address and link text) and what it is linked to. Very long notes come in parts: pass next_offset back as offset.',
    inputSchema: { type: 'object', required: ['id'], properties: { id: str('Note id from search_notes, or words from the note title.'), offset: { type: 'number', description: 'Character to start from, default 0.' }, max_chars: { type: 'number', description: 'How much to return, default 100000.' } } }, read: true, run: (s, a) => readNote(s, a) },
  { name: 'project_categories', description: 'The project categories (Work, Personal, Misc…) and which projects are in each.',
    inputSchema: { type: 'object', properties: {} }, read: true, run: s => s.pcats.map(c => ({ id: c.id, name: c.name, emoji: c.emoji, projects: s.projects.filter(p => p.pcat === c.id).map(p => p.name) })).concat([{ id: null, name: 'No category', projects: s.projects.filter(p => !catOf(s, p)).map(p => p.name) }]) },
  { name: 'timer_status', description: 'Whether the Taskromancer timer runs, how long, the quest in focus, harvested time not yet given to quests (with chunk ids), and the focus session (pomodoro) state.',
    inputSchema: { type: 'object', properties: {} }, read: true, run: s => timerStatus(s) },
  { name: 'add_quest', description: 'Add a quest to a project (needs "Read and change" in Taskromancer settings). Creates the project if it does not exist and create_project is true. For a sub-task use add_objective.',
    inputSchema: { type: 'object', required: ['project', 'title'], properties: { project: str('Project name or id.'), title: str('Quest title.'), estimate: str('Optional estimate like 2h30m.'), create_project: { type: 'boolean' } } }, op: 'add_quest' },
  { name: 'add_note', description: 'Add a note to Taskromancer Notes'+W,
    inputSchema: { type: 'object', required: ['text'], properties: { text: str('Note text; lines starting with "[ ] " become checklist lines.'), category: str('Note category name (created if new), optional.'), pinned: { type: 'boolean' },
      link: { type: 'array', items: { type: 'string' }, description: 'Projects or campaigns to link it to.' } } }, op: 'add_note' },
  { name: 'log_time', description: 'Add time to a quest by hand, like the Time log does (needs "Read and change").',
    inputSchema: { type: 'object', required: ['quest', 'duration'], properties: { quest: str('Quest id, or its title.'), project: str('Project name, helps when titles repeat.'), duration: str('e.g. 45m, 1h20m, 1:20'), day: str('YYYY-MM-DD, default today.'), start: str('Optional start time HH:MM.') } }, op: 'log_time' },
  { name: 'complete_quest', description: 'Mark a quest done or not done (needs "Read and change").',
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, optional.'), done: { type: 'boolean', description: 'Default true.' } } }, op: 'complete_quest' },
  { name: 'update_quest', description: 'Change a quest: title, estimate, Jira key, note, done, frozen, move to another project, or put it under another quest as an objective'+W,
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, helps when titles repeat.'), title: str('New title.'), estimate: str('e.g. 2h30m; empty string removes it.'),
      jira: str('Jira key.'), note: str('Replace the quest note (plain text, "[ ] " lines become checkboxes); empty string clears it.'), append_note: str('Add lines to the end of the note.'), done: { type: 'boolean' }, frozen: { type: 'boolean' },
      move_to_project: str('Project to move the quest (and its objectives) to.'), parent: str('Quest to put this one under as an objective; empty string makes it a quest again.') } }, op: 'update_quest' },
  { name: 'add_objective', description: 'Add an objective (sub-task) under a quest'+W,
    inputSchema: { type: 'object', required: ['quest', 'title'], properties: { quest: str('Parent quest id or title.'), project: str('Project name, optional.'), title: str('Objective title.'), estimate: str('Optional estimate like 45m.') } }, op: 'add_objective' },
  { name: 'delete_quest', description: 'Delete a quest with its objectives and time entries. Ctrl+Z in the app brings it back'+W,
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, optional.') } }, op: 'delete_quest' },
  { name: 'set_focus', description: 'Put a quest in focus (the timer\'s time goes to it), or clear the focus with an empty quest'+W,
    inputSchema: { type: 'object', properties: { quest: str('Quest id or title; empty clears the focus.'), project: str('Project name, optional.') } }, op: 'set_focus' },
  { name: 'add_project', description: 'Create a project, optionally in a category and with first quests'+W,
    inputSchema: { type: 'object', required: ['name'], properties: { name: str('Project name.'), category: str('Project category, e.g. Work.'), quests: { type: 'array', items: { type: 'string' }, description: 'Quest titles to add.' } } }, op: 'add_project' },
  { name: 'update_project', description: 'Rename a project, change its category, freeze or thaw it, add or remove its links'+W,
    inputSchema: { type: 'object', required: ['project'], properties: { project: str('Project name or id.'), name: str('New name.'), category: str('Category; empty string removes it.'), frozen: { type: 'boolean' },
      add_links: { type: 'array', items: { type: 'object', properties: { url: str('Web address or a folder/file path.'), title: str('Link text.') } } }, remove_links: { type: 'array', items: { type: 'string' }, description: 'Links to remove by address or title.' } } }, op: 'update_project' },
  { name: 'delete_project', description: 'Delete a project with all its quests. Ctrl+Z in the app brings it back'+W,
    inputSchema: { type: 'object', required: ['project'], properties: { project: str('Project name or id.') } }, op: 'delete_project' },
  { name: 'add_campaign', description: 'Create a campaign (a goal with a deadline and steps)'+W,
    inputSchema: { type: 'object', required: ['title', 'deadline'], properties: { title: str('Campaign title.'), deadline: str('YYYY-MM-DD.'), start: str('YYYY-MM-DD, default today.'), icon: str('One emoji.'), category: str('Project category, e.g. Work.'), steps: { type: 'array', items: { type: 'string' } } } }, op: 'add_campaign' },
  { name: 'update_campaign', description: 'Change a campaign: title, deadline, icon, category, links; add, tick, untick, rename or remove steps'+W,
    inputSchema: { type: 'object', required: ['campaign'], properties: { campaign: str('Campaign title or id.'), title: str('New title.'), deadline: str('YYYY-MM-DD.'), icon: str('One emoji.'), category: str('Category; empty string removes it.'),
      add_steps: { type: 'array', items: { type: 'string' } }, done_steps: { type: 'array', items: { type: 'string' }, description: 'Steps (text or id) to tick.' }, undone_steps: { type: 'array', items: { type: 'string' } },
      rename_steps: { type: 'array', items: { type: 'object', properties: { step: str('Step text or id.'), title: str('New text.') } } }, remove_steps: { type: 'array', items: { type: 'string' } },
      add_links: { type: 'array', items: { type: 'object', properties: { url: str('Address.'), title: str('Link text.') } } }, remove_links: { type: 'array', items: { type: 'string' } } } }, op: 'update_campaign' },
  { name: 'delete_campaign', description: 'Delete a campaign. Ctrl+Z in the app brings it back'+W,
    inputSchema: { type: 'object', required: ['campaign'], properties: { campaign: str('Campaign title or id.') } }, op: 'delete_campaign' },
  { name: 'update_note', description: 'Change a note: replace its text, add text at the end or start, replace words inside it (keeps formatting, pictures and links), change category, pin, link to or unlink from projects / campaigns'+W,
    inputSchema: { type: 'object', required: ['note'], properties: { note: str('Note id (from search_notes) or words from its title.'),
      text: str('New full text. Replaces everything, including formatting and pictures; prefer replace or append for small changes.'), append: str('Text to add at the end.'), prepend: str('Text to add at the start.'),
      replace: { type: 'array', items: { type: 'object', properties: { find: str('Exact text to find.'), with: str('Text to put instead.'), all: { type: 'boolean', description: 'Every occurrence, not only the first.' } } } },
      category: str('Note category (created if new); empty string removes it.'), pinned: { type: 'boolean' },
      link: { type: 'array', items: { type: 'string' }, description: 'Projects or campaigns to link the note to.' }, unlink: { type: 'array', items: { type: 'string' } } } }, op: 'update_note' },
  { name: 'delete_note', description: 'Delete a note. Ctrl+Z in the app brings it back'+W,
    inputSchema: { type: 'object', required: ['note'], properties: { note: str('Note id or words from its title.') } }, op: 'delete_note' },
  { name: 'timer', description: 'Start, pause, cut (harvest the time so far and keep going) or stop (harvest and stop) the timer'+W,
    inputSchema: { type: 'object', required: ['action'], properties: { action: { type: 'string', enum: ['start', 'pause', 'cut', 'stop'] } } }, op: 'timer' },
  { name: 'give_time', description: 'Give harvested time (from timer_status) to a quest: all of it, one day\'s, or one part'+W,
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, optional.'), day: str('Only parts from this day YYYY-MM-DD.'), chunk: str('Only this part (chunk id).') } }, op: 'give_time' },
  { name: 'discard_time', description: 'Throw away one harvested part (chunk id from timer_status)'+W,
    inputSchema: { type: 'object', required: ['chunk'], properties: { chunk: str('Chunk id.') } }, op: 'discard_time' },
  { name: 'session', description: 'Focus sessions (pomodoro): start, pause, skip to the next phase, stop; or change the minutes and rounds'+W,
    inputSchema: { type: 'object', properties: { action: { type: 'string', enum: ['start', 'pause', 'skip', 'stop', 'settings'] }, work: { type: 'number', description: 'Work minutes.' }, brk: { type: 'number', description: 'Break minutes.' },
      rounds: { type: 'number' }, longBrk: { type: 'number', description: 'Long break minutes (0 = none).' }, longEvery: { type: 'number', description: 'Long break after every N rounds.' } } }, op: 'session' },
  { name: 'add_event', description: 'Add a calendar (Almanac) event'+W,
    inputSchema: { type: 'object', required: ['title'], properties: { title: str('Title.'), date: str('YYYY-MM-DD, today or tomorrow.'), time: str('HH:MM, 24-hour; leave out for all-day.'), duration: str('e.g. 30min, 2h, 3d, 1mo.'),
      repeat: { type: 'string', enum: ['none', 'daily', 'weekly', 'monthly', 'yearly'] }, repeat_every: { type: 'number', description: 'Every N days/weeks/months/years.' }, repeat_on: { type: 'string', enum: ['date', 'weekday', 'last_weekday'], description: 'Monthly and yearly repeats: the same date, or a floating weekday taken from the event date (2027-01-12 with weekday = every 2nd Tuesday).' }, until: str('Last day of the repeats.'),
      category: str('Calendar category from calendar_categories.'), calendar: str('Shared calendar name; leave out for private.'), emoji: str('One emoji.'), notes: str('Notes text.'),
      remind_days_before: { type: 'number' }, count: { type: 'string', enum: ['none', 'to', 'since'], description: 'Show a countdown to it, or days since it.' } } }, op: 'add_event' },
  { name: 'update_event', description: 'Change a calendar event (any field of add_event), or skip one date of a repeating event'+W,
    inputSchema: { type: 'object', required: ['event'], properties: { event: str('Event id (from list_events) or title.'), title: str(''), date: str(''), time: str('HH:MM, or empty for all-day.'), duration: str(''),
      repeat: { type: 'string', enum: ['none', 'daily', 'weekly', 'monthly', 'yearly'] }, repeat_every: { type: 'number' }, repeat_on: { type: 'string', enum: ['date', 'weekday', 'last_weekday'], description: 'Monthly and yearly repeats: the same date, or a floating weekday taken from the event date (2027-01-12 with weekday = every 2nd Tuesday).' }, until: str(''), category: str(''), calendar: str(''), emoji: str(''), notes: str(''),
      remind_days_before: { type: 'number' }, count: { type: 'string', enum: ['none', 'to', 'since'] }, skip_date: str('Leave out this one date of a repeating event.') } }, op: 'update_event' },
  { name: 'delete_event', description: 'Delete a calendar event (all its repeats). Ctrl+Z in the app brings it back'+W,
    inputSchema: { type: 'object', required: ['event'], properties: { event: str('Event id or title.') } }, op: 'delete_event' },
  { name: 'roll', description: 'Roll a randomizer formula, like the Roll button: gives the filled-in sentence and what each slot picked. Or pass text to try a phrase with {Deck name} and (a|b) parts a few times without changing anything (good for testing a new deck line)'+W,
    inputSchema: { type: 'object', properties: { formula: str('Formula name or id; default the current one.'), pick: { type: 'object', additionalProperties: { type: 'string' }, description: 'Choose some slots yourself, e.g. {"Race": "Dwarf"}; the slots that use them ({=Race}) follow.' },
      modules: { type: 'array', items: { type: 'string' }, description: 'Add-ons to switch on for this formula (replaces the current set; [] = none).' },
      text: str('Instead of a formula: a phrase like "(old|young) {Animal} {Place}" to fill in.'), times: { type: 'number', description: 'With text: how many versions, 1-10 (default 3).' } } }, op: 'roll' },
  { name: 'randomizer_settings', description: 'Turn randomizer options on or off: fresh draws (recent items wait until the rest of the deck had a turn), More often / Never marks, no shared words; or start the fresh-draw round over'+W,
    inputSchema: { type: 'object', properties: { fresh_draws: { type: 'boolean' }, more_often_never: { type: 'boolean', description: 'Off: every item has the same chance (marks are kept).' }, no_shared_words: { type: 'boolean' },
      start_over: str('Deck name or id (or "all"): forget which items were drawn this round.') } }, op: 'randomizer_settings' },
  { name: 'update_deck', description: 'Add or remove items of a randomizer deck, replace all items, rename it (other decks that use {Old name} are updated), create a new deck, or mark items More often / Never. Each array element is one item, written exactly as it should show (spaces, not dashes; commas allowed). Items may use {Other deck} and (a|b|c)'+W,
    inputSchema: { type: 'object', required: ['deck'], properties: { deck: str('Deck name or id.'), create: { type: 'boolean', description: 'Make the deck if there is none with that name.' }, name: str('New name.'),
      add: { type: 'array', items: { type: 'string' } }, remove: { type: 'array', items: { type: 'string' } }, items: { type: 'array', items: { type: 'string' }, description: 'Replace all items.' },
      more_often: { type: 'array', items: { type: 'string' }, description: 'Items to come up about twice as often.' }, never: { type: 'array', items: { type: 'string' }, description: 'Items that should not come up (kept in the deck).' },
      normal: { type: 'array', items: { type: 'string' }, description: 'Take the More often / Never mark off these items.' }, group: str('Library group, e.g. "D&D"; empty = none.') } }, op: 'update_deck' },
  { name: 'delete_deck', description: 'Delete a randomizer deck. Ctrl+Z in the app brings it back'+W, inputSchema: { type: 'object', required: ['deck'], properties: { deck: str('Deck name or id.') } }, op: 'delete_deck' },
  { name: 'new_formula', description: 'Make a randomizer formula from decks'+W,
    inputSchema: { type: 'object', required: ['name'], properties: { name: str('Formula name.'), decks: { type: 'array', items: { type: 'string' }, description: 'Decks, one slot each (amount 1, label = deck name).' }, group: str('Group, e.g. "Characters" or "D&D"; empty = none.'), emoji: str('Icon.'), template: str('Sentence with {Slot} places; [optional parts]; several lines make a card.'), daily: { type: 'boolean', description: 'Can show up as the daily prompt.' },
      module: { type: 'boolean', description: 'Make it an add-on (+Pet, +Mount…): it is switched on under other formulas and rolls with them; its template and decks can use their slots.' }, module_for: str('For an add-on: the group whose formulas offer it; empty = every formula.'),
      modules: { type: 'array', items: { type: 'string' }, description: 'Add-ons switched on for this formula.' },
      slots: { type: 'array', items: { type: 'object', properties: { deck: str('Deck name or id.'), amount: { type: 'number' }, label: str('Slot label, used in the template and in {=Label}.') }, required: ['deck'] }, description: 'Slots with amount and label' } } }, op: 'new_formula' },
  { name: 'update_formula', description: 'Change a randomizer formula: name, group, icon, template, daily, add-on settings, switched-on add-ons; replace, add or remove slots'+W,
    inputSchema: { type: 'object', required: ['formula'], properties: { formula: str('Formula name or id.'), name: str('New name.'), group: str('Group, e.g. "Characters" or "D&D"; empty = none.'), emoji: str('Icon.'), template: str('Sentence with {Slot} places; [optional parts]; several lines make a card.'), daily: { type: 'boolean', description: 'Can show up as the daily prompt.' },
      module: { type: 'boolean', description: 'Make it an add-on (+Pet, +Mount…): it is switched on under other formulas and rolls with them; its template and decks can use their slots.' }, module_for: str('For an add-on: the group whose formulas offer it; empty = every formula.'),
      modules: { type: 'array', items: { type: 'string' }, description: 'Add-ons switched on for this formula.' },
      slots: { type: 'array', items: { type: 'object', properties: { deck: str('Deck name or id.'), amount: { type: 'number' }, label: str('Slot label, used in the template and in {=Label}.') }, required: ['deck'] }, description: 'Replace all slots.' },
      add_slots: { type: 'array', items: { type: 'object', properties: { deck: str('Deck'), amount: { type: 'number' }, label: str('Label') }, required: ['deck'] } }, remove_slots: { type: 'array', items: { type: 'string' }, description: 'Slot labels to take out.' } } }, op: 'update_formula' },
  { name: 'add_to_formula', description: 'Add a deck slot to a randomizer formula'+W,
    inputSchema: { type: 'object', required: ['formula', 'deck'], properties: { formula: str('Formula name or id.'), deck: str('Deck name or id.'), amount: { type: 'number', description: 'How many items to pick.' }, label: str('Slot label (used in the template).') } }, op: 'add_to_formula' },
  { name: 'set_week_plan', description: 'Set planned hours per project for a week in the week plan (Campaigns tab)'+W+' Hours are usually 4 (half a day) or 8 (a day) per project per day, added up for the week. Projects not listed keep their plan unless replace is true.',
    inputSchema: { type: 'object', required: ['plan'], properties: { week: str('this_week (default), last_week, next_week, or any day YYYY-MM-DD of the week.'),
      plan: { type: 'object', additionalProperties: { anyOf: [{ type: 'number' }, { type: 'string' }] }, description: 'Project name or id -> hours for the week (number like 16, or text like "12h30m"); 0 or "" takes the project out of the plan.' },
      replace: { type: 'boolean', description: 'Clear the rest of that week\'s plan first.' } } }, op: 'set_week_plan' },
  { name: 'set_project_category', description: 'Put a project into a category, creating the category if needed (needs "Read and change"). Use an empty category to remove it.',
    inputSchema: { type: 'object', required: ['project', 'category'], properties: { project: str('Project name or id.'), category: str('Category name, e.g. Work.') } }, op: 'set_project_category' },
];

export async function callTool(name, args) {
  const t = TOOLS.find(x => x.name === name); if (!t) throw new Error(`Unknown tool ${name}`);
  if (t.read) { const s = load(); mustRead(s); return t.run(s, args || {}); }
  return viaApp(t.op, args || {});
}


export const INSTRUCTIONS = 'Taskromancer is the user\'s time and quest tracker. Time is grouped project -> quest -> objective; projects can have a category (Work, Personal…). For reports use time_summary. For notes: search_notes finds them, read_note gives the whole text. Also: campaigns (goals with steps), the calendar (list_events), the timer and focus sessions, and the randomizer. Changes need "Read and change" in the app settings; each change is one undo step in the app, deletions included.';
export const listTools = () => TOOLS.map(({ name, description, inputSchema }) => ({ name, description, inputSchema }));
