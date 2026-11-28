// node --test tests/pick.test.js
// 2026-11-28: the profile dropdown showed config.json's defaultProfile (qwen3.6-mtp) while qwen3.8-27b-nvfp4-mtp ran,
// and Restart sends the dropdown's value, so one click would have switched the model everyone uses.
const test = require('node:test');
const assert = require('node:assert');
const { profileToShow, restartQuestion, stopQuestion } = require('../public/pick');

const names = ['qwen3.6-mtp', 'qwen3.8-27b-nvfp4-mtp', 'bonsai2-27b'];

test('the dropdown follows the running profile until the user picks one', () => {
  const st = { running: true, profile: 'qwen3.8-27b-nvfp4-mtp' };
  assert.strictEqual(profileToShow(st, names, 'qwen3.6-mtp', false), 'qwen3.8-27b-nvfp4-mtp');
  assert.strictEqual(profileToShow(st, names, 'bonsai2-27b', true), 'bonsai2-27b', 'a choice the user made stays');
});

test('stopped, unknown or missing profiles leave the dropdown as it is', () => {
  assert.strictEqual(profileToShow({ running: false, profile: null }, names, 'qwen3.6-mtp', false), 'qwen3.6-mtp');
  assert.strictEqual(profileToShow({ running: true, profile: 'gone-profile' }, names, 'qwen3.6-mtp', false), 'qwen3.6-mtp');
  assert.strictEqual(profileToShow(null, names, 'qwen3.6-mtp', false), 'qwen3.6-mtp');
});

test('Restart asks before switching the model, not when it restarts the same one', () => {
  assert.strictEqual(restartQuestion({ running: true, profile: 'a' }, 'a'), null);
  assert.match(restartQuestion({ running: true, profile: 'a' }, 'b'), /a.*b/s);
  assert.strictEqual(restartQuestion({ running: false, profile: null }, 'b'), null, 'nothing running: Restart just starts');
});

test('Stop always asks while a profile runs', () => {
  assert.match(stopQuestion({ running: true, profile: 'a' }), /a/);
  assert.strictEqual(stopQuestion({ running: false }), null);
});
