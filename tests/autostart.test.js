// node --test tests/autostart.test.js
// Everything outside the process is stubbed: no nvidia-smi call, no llama-server start, no sleep.
const test = require('node:test');
const assert = require('node:assert');
const net = require('net');
const { autoStart, isPortListening } = require('../lib/autostart');

const config = {
  autoStartOnBoot: true,
  defaultProfile: 'qwen3.8-27b-nvfp4-mtp',
  profiles: { 'qwen3.8-27b-nvfp4-mtp': { port: 11435 }, 'qwen3.6-mtp': { port: 11435 } },
};

function deps(over = {}) {
  const calls = { start: [], gpu: 0, sleep: [], log: [] };
  const d = {
    portListening: async () => false,
    gpuCheck: () => { calls.gpu++; return true; },
    start: (name) => { calls.start.push(name); return { pid: 4242, port: 11435, logFile: 'x.log' }; },
    running: () => null,
    sleep: async (ms) => { calls.sleep.push(ms); },
    log: (l) => calls.log.push(l),
    gpuTries: 5,
    gpuDelayMs: 7000,
    ...over,
  };
  return { d, calls };
}

test('port busy -> skip, start never called', async () => {
  const { d, calls } = deps({ portListening: async () => true });
  assert.strictEqual(await autoStart(config, d), 'skip-port-busy');
  assert.deepStrictEqual(calls.start, []);
  assert.match(calls.log[0], /already listens on :11435/);
});

test('manager says llama-server runs -> skip, no duplicate', async () => {
  const { d, calls } = deps({ running: () => ({ profile: 'qwen3.8-27b-nvfp4-mtp', pid: 1128 }) });
  assert.strictEqual(await autoStart(config, d), 'skip-running');
  assert.deepStrictEqual(calls.start, []);
});

test('port free, GPU ok -> start called once with defaultProfile', async () => {
  const { d, calls } = deps();
  assert.strictEqual(await autoStart(config, d), 'started');
  assert.deepStrictEqual(calls.start, ['qwen3.8-27b-nvfp4-mtp']);
  assert.match(calls.log.at(-1), /started "qwen3.8-27b-nvfp4-mtp" pid 4242/);
});

test('nvidia-smi fails twice then answers -> retries with delay, then starts', async () => {
  let n = 0;
  const { d, calls } = deps({ gpuCheck: () => ++n >= 3 });
  assert.strictEqual(await autoStart(config, d), 'started');
  assert.strictEqual(n, 3);
  assert.deepStrictEqual(calls.sleep, [7000, 7000]);
  assert.deepStrictEqual(calls.start, ['qwen3.8-27b-nvfp4-mtp']);
});

test('nvidia-smi never answers -> gives up, start never called', async () => {
  const { d, calls } = deps({ gpuCheck: () => false });
  assert.strictEqual(await autoStart(config, d), 'gpu-not-ready');
  assert.deepStrictEqual(calls.start, []);
  assert.match(calls.log.at(-1), /never answered after 5 tries/);
});

test('autoStartOnBoot off or missing -> nothing at all', async () => {
  const { d, calls } = deps();
  assert.strictEqual(await autoStart({ ...config, autoStartOnBoot: false }, d), 'disabled');
  assert.strictEqual(await autoStart({ defaultProfile: 'x', profiles: {} }, d), 'disabled');
  assert.deepStrictEqual(calls, { start: [], gpu: 0, sleep: [], log: [] });
});

test('start throws -> logged as ERROR, returns error', async () => {
  const { d, calls } = deps({ start: () => { throw new Error('model file not found: X'); } });
  assert.strictEqual(await autoStart(config, d), 'error');
  assert.match(calls.log.at(-1), /ERROR starting .*model file not found/);
});

test('real port probe: listening vs free', async () => {
  const srv = net.createServer().listen(0, '127.0.0.1');
  await new Promise((r) => srv.once('listening', r));
  const port = srv.address().port;
  assert.strictEqual(await isPortListening(port), true);
  await new Promise((r) => srv.close(r));
  assert.strictEqual(await isPortListening(port), false);
});
