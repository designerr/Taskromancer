#!/usr/bin/env node
// Taskromancer MCP server: lets Claude (Claude Desktop, Claude Code) read your time, quests and notes,
// and, when you allow it in Taskromancer's settings, add quests, notes and time.
//
// No dependencies, only Node.js 18+. Claude starts it as:  node taskromancer-mcp.mjs
//
// How it talks to the app:
//   reading  -> it reads %APPDATA%\com.taskromancer.app\data.json, which the app keeps saved;
//   changing -> it drops a request into ...\mcp\inbox\, the running app carries it out (so undo,
//               backups and the screen stay right) and answers in ...\mcp\outbox\.
// Settings -> "Claude access" in the app decides: Off, Read only, or Read and change.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import readline from 'node:readline';

const VERSION = '1.0.0';
const argData = (() => { const i = process.argv.indexOf('--data'); return i > 0 ? process.argv[i + 1] : null; })();
const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const DATA_DIR = argData || process.env.TASKROMANCER_DATA ||
  (fs.existsSync(path.join(HERE, 'data.json')) ? HERE : null) ||   // the app puts this file next to its data
  path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'com.taskromancer.app');
const DATA_FILE = path.join(DATA_DIR, 'data.json');
const INBOX = path.join(DATA_DIR, 'mcp', 'inbox');
const OUTBOX = path.join(DATA_DIR, 'mcp', 'outbox');

// ---------- data ----------
function load() {
  let raw;
  try { raw = fs.readFileSync(DATA_FILE, 'utf8'); }
  catch { throw new Error(`Taskromancer data not found at ${DATA_FILE}. Open the Taskromancer desktop app once so it saves its data.`); }
  const s = JSON.parse(raw.replace(/^﻿/, ''));
  for (const k of ['projects', 'quests', 'notes', 'cats', 'pcats', 'log', 'pending']) if (!Array.isArray(s[k])) s[k] = [];
  s.ui ||= {}; s.quests.forEach(q => { q.days ||= {}; });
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

// ---------- read tools ----------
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
  return s.projects.filter(p => a.include_frozen || !p.frozen).map(p => {
    const qs = s.quests.filter(q => q.projectId === p.id && !q.parentId && (a.include_done || !q.done) && (a.include_frozen || !q.frozen));
    const spent = q => Object.values(q.days).reduce((x, y) => x + y, 0) + s.quests.filter(c => c.parentId === q.id).reduce((x, c) => x + spent(c), 0);
    return { id: p.id, project: p.name, category: catName(catOf(s, p)), frozen: !!p.frozen,
      quests: qs.map(q => ({ id: q.id, quest: q.title, done: !!q.done, spent: fmt(spent(q)), estimate: q.est ? fmt(q.est * 60000) : null, jira: q.jira || undefined,
        objectives: s.quests.filter(c => c.parentId === q.id).map(c => ({ id: c.id, title: c.title, done: !!c.done })) })) };
  });
}
function timeLog(s, a) {
  const [d] = range(a.day || 'today'); const t = ts => { const x = new Date(ts); return `${pad(x.getHours())}:${pad(x.getMinutes())}`; };
  return { day: d, entries: s.log.filter(x => x.d === d).sort((x, y) => (x.s || 0) - (y.s || 0)).map(x => { const q = s.quests.find(z => z.id === x.q), p = q && s.projects.find(z => z.id === q.projectId);
    return { quest: q?.title || '(deleted quest)', project: p?.name, from: x.s ? t(x.s) : null, to: x.s ? t(x.e || x.s + x.ms) : null, time: fmt(x.ms), source: x.src }; }) };
}
function searchNotes(s, a) {
  const q = String(a.query || '').toLowerCase(), lim = Math.min(50, a.limit || 15);
  return s.notes.filter(n => !q || (n.text || '').toLowerCase().includes(q)).sort((x, y) => (y.updatedAt || 0) - (x.updatedAt || 0)).slice(0, lim)
    .map(n => ({ id: n.id, category: s.cats.find(c => c.id === n.cat)?.name || null, pinned: !!n.pinned, updated: n.updatedAt ? new Date(n.updatedAt).toISOString().slice(0, 16).replace('T', ' ') : null, text: (n.text || '').slice(0, 2000) }));
}
function timerStatus(s) {
  const t = s.timer || {}, el = (t.acc || 0) + (t.state === 'running' && t.runStart ? Date.now() - t.runStart : 0);
  const f = s.focus && s.quests.find(q => q.id === s.focus);
  return { state: t.state || 'idle', elapsed: fmt(el), focus_quest: f?.title || null, harvested_not_allocated: fmt(s.pending.reduce((a, c) => a + (c.ms || 0), 0)),
    note: 'Read from the last save; the app saves within a second of any change.' };
}

// ---------- changes, carried out by the running app ----------
async function viaApp(op, args) {
  const s = load(); mustRead(s);
  if (access(s) !== 'write') throw new Error('Taskromancer allows reading only. To let Claude add quests, notes or time, open Settings -> Claude access -> "Read and change".');
  fs.mkdirSync(INBOX, { recursive: true }); fs.mkdirSync(OUTBOX, { recursive: true });
  const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 8), inF = path.join(INBOX, id + '.json'), outF = path.join(OUTBOX, id + '.json');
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
const TOOLS = [
  { name: 'time_summary', description: 'Time tracked in Taskromancer for a day or period: total, per project category (Work, Personal…), per project with its quests, and per day. Use for daily/weekly/monthly reports.',
    inputSchema: { type: 'object', properties: { from: str('Start: YYYY-MM-DD or today, yesterday, this_week, last_week, this_month, last_month, this_year. Default today.'), to: str('End day YYYY-MM-DD (only with a date in "from").'), category: str('Only count projects in this category, e.g. "Work".') } }, read: true, run: (s, a) => timeSummary(s, a) },
  { name: 'list_projects', description: 'Projects with their category and quests (ids, done, time spent, estimate, objectives). Use the ids with the other tools.',
    inputSchema: { type: 'object', properties: { include_done: { type: 'boolean' }, include_frozen: { type: 'boolean' } } }, read: true, run: (s, a) => listProjects(s, a) },
  { name: 'time_log', description: 'Every time entry of one day with start/end times, quest and project.',
    inputSchema: { type: 'object', properties: { day: str('YYYY-MM-DD, today or yesterday. Default today.') } }, read: true, run: (s, a) => timeLog(s, a) },
  { name: 'search_notes', description: 'Search Taskromancer notes by text (empty query = latest notes).',
    inputSchema: { type: 'object', properties: { query: str('Words to look for.'), limit: { type: 'number', description: 'Up to 50, default 15.' } } }, read: true, run: (s, a) => searchNotes(s, a) },
  { name: 'project_categories', description: 'The project categories (Work, Personal, Misc…) and which projects are in each.',
    inputSchema: { type: 'object', properties: {} }, read: true, run: s => s.pcats.map(c => ({ id: c.id, name: c.name, emoji: c.emoji, projects: s.projects.filter(p => p.pcat === c.id).map(p => p.name) })).concat([{ id: null, name: 'No category', projects: s.projects.filter(p => !catOf(s, p)).map(p => p.name) }]) },
  { name: 'timer_status', description: 'Whether the Taskromancer timer runs, how long, the quest in focus and time not yet given to quests.',
    inputSchema: { type: 'object', properties: {} }, read: true, run: s => timerStatus(s) },
  { name: 'add_quest', description: 'Add a quest to a project (needs "Read and change" in Taskromancer settings). Creates the project if it does not exist and create_project is true.',
    inputSchema: { type: 'object', required: ['project', 'title'], properties: { project: str('Project name or id.'), title: str('Quest title.'), estimate: str('Optional estimate like 2h30m.'), create_project: { type: 'boolean' } } }, op: 'add_quest' },
  { name: 'add_note', description: 'Add a note to Taskromancer Notes (needs "Read and change").',
    inputSchema: { type: 'object', required: ['text'], properties: { text: str('Note text; lines starting with "[ ] " become checklist lines.'), category: str('Note category name, optional.') } }, op: 'add_note' },
  { name: 'log_time', description: 'Add time to a quest by hand, like the Time log does (needs "Read and change").',
    inputSchema: { type: 'object', required: ['quest', 'duration'], properties: { quest: str('Quest id, or its title.'), project: str('Project name, helps when titles repeat.'), duration: str('e.g. 45m, 1h20m, 1:20'), day: str('YYYY-MM-DD, default today.'), start: str('Optional start time HH:MM.') } }, op: 'log_time' },
  { name: 'complete_quest', description: 'Mark a quest done or not done (needs "Read and change").',
    inputSchema: { type: 'object', required: ['quest'], properties: { quest: str('Quest id or title.'), project: str('Project name, optional.'), done: { type: 'boolean', description: 'Default true.' } } }, op: 'complete_quest' },
  { name: 'set_project_category', description: 'Put a project into a category, creating the category if needed (needs "Read and change"). Use an empty category to remove it.',
    inputSchema: { type: 'object', required: ['project', 'category'], properties: { project: str('Project name or id.'), category: str('Category name, e.g. Work.') } }, op: 'set_project_category' },
];

async function callTool(name, args) {
  const t = TOOLS.find(x => x.name === name); if (!t) throw new Error(`Unknown tool ${name}`);
  if (t.read) { const s = load(); mustRead(s); return t.run(s, args || {}); }
  return viaApp(t.op, args || {});
}

const send = m => process.stdout.write(JSON.stringify(m) + '\n');
const rl = readline.createInterface({ input: process.stdin });
rl.on('line', async line => {
  if (!line.trim()) return; let m; try { m = JSON.parse(line); } catch { return; }
  const reply = result => m.id !== undefined && send({ jsonrpc: '2.0', id: m.id, result });
  const fail = (code, message) => m.id !== undefined && send({ jsonrpc: '2.0', id: m.id, error: { code, message } });
  try {
    switch (m.method) {
      case 'initialize': return reply({ protocolVersion: m.params?.protocolVersion || '2025-06-18', capabilities: { tools: {} }, serverInfo: { name: 'taskromancer', version: VERSION },
        instructions: 'Taskromancer is the user\'s time and quest tracker. Time is grouped project -> quest -> objective; projects can have a category (Work, Personal…). For reports use time_summary.' });
      case 'ping': return reply({});
      case 'tools/list': return reply({ tools: TOOLS.map(({ name, description, inputSchema }) => ({ name, description, inputSchema })) });
      case 'tools/call': {
        try { const r = await callTool(m.params?.name, m.params?.arguments); return reply({ content: [{ type: 'text', text: JSON.stringify(r, null, 1) }] }); }
        catch (e) { return reply({ content: [{ type: 'text', text: String(e.message || e) }], isError: true }); }
      }
      default: if (m.method?.startsWith('notifications/')) return; return fail(-32601, `Method not found: ${m.method}`);
    }
  } catch (e) { fail(-32603, String(e.message || e)); }
});
