require('dotenv').config();
const express = require('express');
const http = require('http');
const WebSocket = require('ws');
const path = require('path');
const { loadKnowledgeBase } = require('./kb-loader');
const { streamAssistance } = require('./claude-assist');

const app = express();
const server = http.createServer(app);
const wss = new WebSocket.Server({ server, path: '/ws' });

app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

wss.on('connection', (ws) => {
  ws.send(JSON.stringify({ type: 'ready' }));

  ws.on('message', async (data) => {
    let msg;
    try { msg = JSON.parse(data); } catch { return; }

    if (msg.type !== 'transcript' || !msg.text?.trim()) return;

    ws.send(JSON.stringify({ type: 'suggestion_start' }));

    try {
      await streamAssistance(msg.text.trim(), (chunk) => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'chunk', text: chunk }));
        }
      });
    } catch (err) {
      console.error('Claude error:', err.message);
      ws.send(JSON.stringify({ type: 'error', message: err.message }));
    }

    ws.send(JSON.stringify({ type: 'suggestion_end' }));
  });

  ws.on('error', console.error);
});

async function start() {
  const count = await loadKnowledgeBase();
  const PORT = process.env.PORT || 3001;

  server.listen(PORT, () => {
    console.log('\n╔══════════════════════════════════════╗');
    console.log('║       Call Assist — AI Whisper        ║');
    console.log('╚══════════════════════════════════════╝');
    console.log(`\n  Dashboard → http://localhost:${PORT}`);
    console.log(`  KB files  → ${count} loaded`);
    console.log(`  Model     → ${process.env.CLAUDE_MODEL || 'claude-haiku-5-5'}`);
    console.log('\n  Open the dashboard in Chrome and start a call.\n');
  });
}

start().catch(console.error);
