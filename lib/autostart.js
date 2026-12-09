// Start config.defaultProfile when the control server starts, if config.autoStartOnBoot is true.
// Added 2026-12-09 so this machine comes back by itself after a Windows Update reboot + sign-in.
// Every outside effect (port probe, nvidia-smi, manager.start, sleep, log) is injectable for tests.
const fs = require('fs');
const net = require('net');
const path = require('path');
const { execFileSync } = require('child_process');

const LOG_PATH = path.join(__dirname, '..', 'logs', 'autostart.log');

function isPortListening(port, host = '127.0.0.1', timeoutMs = 1500) {
  return new Promise((resolve) => {
    const sock = net.connect({ port, host });
    const done = (v) => { sock.destroy(); resolve(v); };
    sock.setTimeout(timeoutMs, () => done(false));
    sock.once('connect', () => done(true));
    sock.once('error', () => done(false));
  });
}

function gpuReady() {
  try {
    const out = execFileSync('nvidia-smi', ['--query-gpu=index', '--format=csv,noheader'], { encoding: 'utf8', timeout: 10000 });
    return out.trim().length > 0;
  } catch (err) {
    return false;
  }
}

function fileLog(line) {
  const msg = `${new Date().toISOString()} autostart: ${line}`;
  console.log(msg);
  try {
    fs.mkdirSync(path.dirname(LOG_PATH), { recursive: true });
    fs.appendFileSync(LOG_PATH, msg + '\n');
  } catch (err) {
    // logging must never stop the control server
  }
}

// Returns one of: 'disabled', 'skip-running', 'skip-port-busy', 'gpu-not-ready', 'started', 'error'.
async function autoStart(config, deps = {}) {
  const {
    portListening = isPortListening,
    gpuCheck = gpuReady,
    start = (name) => require('./manager').start(name),
    running = () => require('./manager').currentlyRunning(),
    sleep = (ms) => new Promise((r) => setTimeout(r, ms)),
    log = fileLog,
    gpuTries = 12,
    gpuDelayMs = 10000,
  } = deps;

  if (!config.autoStartOnBoot) return 'disabled';
  const name = config.defaultProfile;
  const profile = config.profiles && config.profiles[name];
  if (!profile) { log(`ERROR defaultProfile "${name}" not in config.profiles, nothing started`); return 'error'; }
  const port = profile.port;

  try {
    const cur = running();
    if (cur) { log(`skip: profile "${cur.profile}" already running (pid ${cur.pid})`); return 'skip-running'; }
  } catch (err) { /* fall through to the port check */ }

  if (await portListening(port)) { log(`skip: something already listens on :${port}, not starting "${name}"`); return 'skip-port-busy'; }

  let ok = false;
  for (let i = 1; i <= gpuTries; i++) {
    if (await gpuCheck()) { ok = true; break; }
    log(`nvidia-smi not answering (try ${i}/${gpuTries}), waiting ${gpuDelayMs / 1000} s`);
    if (i < gpuTries) await sleep(gpuDelayMs);
  }
  if (!ok) { log(`ERROR GPU never answered after ${gpuTries} tries, "${name}" not started`); return 'gpu-not-ready'; }

  // The port may have been taken while we waited for the GPU.
  if (await portListening(port)) { log(`skip: :${port} came up while waiting for the GPU, not starting "${name}"`); return 'skip-port-busy'; }

  try {
    const st = start(name);
    log(`started "${name}" pid ${st.pid} on :${st.port}, log ${path.basename(st.logFile || '')}`);
    return 'started';
  } catch (err) {
    log(`ERROR starting "${name}": ${err.message}`);
    return 'error';
  }
}

module.exports = { autoStart, isPortListening, gpuReady };
