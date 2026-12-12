#!/usr/bin/env node
// Taskromancer MCP server: lets Claude (Claude Desktop, Claude Code) read and, when allowed, change Taskromancer.
// No dependencies, only Node.js 18+. Claude starts it as:  node taskromancer-mcp.mjs
//
// This file only speaks the MCP protocol. The tools live in taskromancer-mcp-core.mjs next to it.
// When the app updates that file, this server loads the new one by itself and tells Claude the tool list changed,
// so there is no need to restart Claude after an app update.

import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { pathToFileURL, fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CORE = path.join(HERE, 'taskromancer-mcp-core.mjs');
let core = null, coreStamp = '', toolsKey = '', ready = false;
const stampOf = () => { try { const st = fs.statSync(CORE); return `${st.mtimeMs}-${st.size}`; } catch { return ''; } };
async function getCore() {
  const st = stampOf();
  if (core && st === coreStamp) return core;
  if (!st) { if (core) return core; throw new Error(`Taskromancer connector files are incomplete: ${CORE} is missing. Open Taskromancer once so it puts them back.`); }
  try { core = await import(pathToFileURL(CORE).href + '?v=' + encodeURIComponent(st)); coreStamp = st; }
  catch (e) { if (core) return core; throw e; }   // a half-written file: keep the old tools until the next try
  const key = JSON.stringify(core.listTools());
  if (toolsKey && key !== toolsKey && ready) send({ jsonrpc: '2.0', method: 'notifications/tools/list_changed' });
  toolsKey = key; return core;
}
// the app replaces the file while Claude keeps this server running: notice it without waiting for a request
fs.watchFile(CORE, { interval: 3000 }, () => { getCore().catch(() => {}); });

const send = m => process.stdout.write(JSON.stringify(m) + '\n');
const rl = readline.createInterface({ input: process.stdin });
rl.on('line', async line => {
  if (!line.trim()) return; let m; try { m = JSON.parse(line); } catch { return; }
  const reply = result => m.id !== undefined && send({ jsonrpc: '2.0', id: m.id, result });
  const fail = (code, message) => m.id !== undefined && send({ jsonrpc: '2.0', id: m.id, error: { code, message } });
  try {
    switch (m.method) {
      case 'initialize': { const c = await getCore();
        return reply({ protocolVersion: m.params?.protocolVersion || '2025-06-18', capabilities: { tools: { listChanged: true } }, serverInfo: { name: 'taskromancer', version: c.VERSION }, instructions: c.INSTRUCTIONS }); }
      case 'notifications/initialized': ready = true; return;
      case 'ping': return reply({});
      case 'tools/list': { const c = await getCore(); ready = true; return reply({ tools: c.listTools() }); }
      case 'tools/call': {
        try { const c = await getCore(); const r = await c.callTool(m.params?.name, m.params?.arguments); return reply({ content: [{ type: 'text', text: JSON.stringify(r, null, 1) }] }); }
        catch (e) { return reply({ content: [{ type: 'text', text: String(e.message || e) }], isError: true }); }
      }
      default: if (m.method?.startsWith('notifications/')) return; return fail(-32601, `Method not found: ${m.method}`);
    }
  } catch (e) { fail(-32603, String(e.message || e)); }
});
