import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { WebSocket, WebSocketServer } from 'ws';

const WORLD_SIZE = 480;
const MAX_PLAYERS = 8;
const TICK_MS = 50;
const COMMAND_TIMEOUT_MS = 350;
const headers = {
  'Cross-Origin-Opener-Policy': 'same-origin',
  'Cross-Origin-Embedder-Policy': 'require-corp',
  'Cross-Origin-Resource-Policy': 'same-origin',
  'Cache-Control': 'no-store',
};
const clamp = (value) => Math.max(12, Math.min(WORLD_SIZE - 12, value));

export async function start({ host = '127.0.0.1', port = 0 } = {}) {
  const page = await readFile(new URL('./index.html', import.meta.url));
  const server = createServer((req, res) => {
    const found = req.method === 'GET' && req.url === '/';
    res.writeHead(found ? 200 : 404, { ...headers, 'Content-Type': 'text/html; charset=utf-8' });
    res.end(found ? page : '404');
  });
  const sockets = new WebSocketServer({ noServer: true, maxPayload: 1024 });
  const players = new Map();
  const vehicle = { x: 100, y: 100, driver: null };
  let nextId = 1;
  let tick = 0;

  server.on('upgrade', (req, socket, head) => {
    const origin = req.headers.origin;
    if (req.url !== '/ws' || origin !== `http://${req.headers.host}` || players.size >= MAX_PLAYERS) {
      socket.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n');
      return;
    }
    sockets.handleUpgrade(req, socket, head, (ws) => {
      const id = nextId++;
      const player = { id, x: 80, y: 100 + ((id - 1) % MAX_PLAYERS) * 28, dx: 0, dy: 0, updatedAt: 0 };
      players.set(ws, player);
      ws.on('error', () => ws.terminate());
      ws.on('close', () => {
        players.delete(ws);
        if (vehicle.driver === id) vehicle.driver = null;
      });
      ws.send(JSON.stringify({ type: 'welcome', id }));
      ws.on('message', (raw, binary) => {
        if (binary) return;
        let msg;
        try {
          msg = JSON.parse(raw.toString());
        } catch {
          return;
        }
        if (msg?.type === 'input' && [-1, 0, 1].includes(msg.dx) && [-1, 0, 1].includes(msg.dy)) {
          Object.assign(player, { dx: msg.dx, dy: msg.dy, updatedAt: performance.now() });
        }
        if (msg?.type === 'interact') {
          if (vehicle.driver === id) {
            vehicle.driver = null;
            player.x = clamp(vehicle.x - 20);
          } else if (vehicle.driver === null && Math.hypot(player.x - vehicle.x, player.y - vehicle.y) <= 26) {
            vehicle.driver = id;
          }
        }
      });
    });
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, host, resolve);
  });
  const timer = setInterval(() => {
    const now = performance.now();
    for (const player of players.values()) {
      const driving = vehicle.driver === player.id;
      if (now - player.updatedAt < COMMAND_TIMEOUT_MS) {
        const speed = (driving ? 9 : 4) / (Math.hypot(player.dx, player.dy) || 1);
        player.x = clamp(player.x + player.dx * speed);
        player.y = clamp(player.y + player.dy * speed);
      }
      if (driving) Object.assign(vehicle, { x: player.x, y: player.y });
    }
    const state = JSON.stringify({
      type: 'snapshot', tick: ++tick, vehicle,
      players: [...players.values()].map(({ id, x, y }) => ({ id, x, y })),
    });
    for (const ws of players.keys()) {
      if (ws.readyState === WebSocket.OPEN && ws.bufferedAmount < 64 * 1024) ws.send(state);
    }
  }, TICK_MS);

  return {
    url: `http://${host}:${server.address().port}`,
    close: () => {
      clearInterval(timer);
      for (const ws of players.keys()) ws.terminate();
      sockets.close();
      return new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
    },
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const instance = await start({ port: Number(process.env.PORT ?? 8080) });
  console.log(instance.url);
}
