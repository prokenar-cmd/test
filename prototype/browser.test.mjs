import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chromium } from 'playwright';
import { start } from './server.mjs';

test('two isolated browsers share players and a vehicle', { timeout: 25_000 }, async (t) => {
  const server = await start();
  t.after(() => server.close());
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  t.after(() => browser.close());

  async function connect() {
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.addInitScript(() => {
      const NativeSocket = window.WebSocket;
      window.WebSocket = class extends NativeSocket {
        constructor(...args) {
          super(...args);
          this.addEventListener('message', ({ data }) => {
            const state = JSON.parse(data);
            if (state.type === 'snapshot') window.snapshot = state;
          });
        }
      };
    });
    const response = await page.goto(server.url);
    assert.equal(response.headers()['cross-origin-resource-policy'], 'same-origin');
    assert.equal(await page.evaluate(() => crossOriginIsolated), true);
    return { page, context };
  }
  const { page: first, context: firstContext } = await connect();
  const { page: second } = await connect();
  for (const page of [first, second]) {
    await page.waitForFunction(() => window.snapshot?.players.length === 2);
    assert.match(await page.locator('#status').textContent(), /На площадке: 2/);
    assert.deepEqual(await page.locator('canvas').evaluate((canvas) =>
      Array.from(canvas.getContext('2d').getImageData(80, 100, 1, 1).data).slice(0, 3)),
    page === first ? [183, 239, 212] : [236, 240, 238]);
  }

  await second.keyboard.down('ArrowRight');
  await first.waitForFunction(() => window.snapshot?.players.find(({ id }) => id === 2)?.x >= 92);
  await second.keyboard.up('ArrowRight');
  await first.keyboard.press('e');
  await second.waitForFunction(() => window.snapshot?.vehicle.driver === 1);
  await first.keyboard.down('ArrowRight');
  await second.waitForFunction(() => window.snapshot?.vehicle.x > 115);
  await first.keyboard.up('ArrowRight');
  await firstContext.close();
  await second.waitForFunction(() =>
    window.snapshot?.players.length === 1 && window.snapshot.vehicle.driver === null);
  const { page: replacement } = await connect();
  await replacement.waitForFunction(() => window.snapshot?.players.length === 2);
  await second.waitForFunction(() => window.snapshot?.players.some(({ id }) => id === 3));
});
