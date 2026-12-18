import assert from 'node:assert/strict';
import { test } from 'node:test';
import { N64Reader } from '../src/quiver-input.js';

function pad(buttons: number[] = [], axes = [0, 0, 0, 0], override: Partial<Gamepad> = {}) {
  return {
    id: 'Xbox 360 Controller (STANDARD GAMEPAD Vendor: 045e Product: 028e)',
    index: 0,
    connected: true,
    mapping: 'standard',
    buttons: Array.from({ length: 17 }, (_, index) => ({
      pressed: buttons.includes(index),
      value: Number(buttons.includes(index)),
      touched: false,
    })),
    axes,
    ...override,
  } as Gamepad;
}

test('learning discards held navigation, waits for release and records a button once', () => {
  const reader = new N64Reader();
  for (const controls of [[0], [0], [], [1], [1]]) {
    assert.equal(reader.sample([pad(controls)], []), undefined);
  }
  assert.equal(reader.sample([pad()], []), 1);
  assert.equal(reader.sample([pad()], []), undefined);
  reader.sample([pad([1])], [1]);
  assert.match(reader.hint, /already assigned/);
  assert.equal(reader.sample([pad()], [1]), undefined);
  reader.sample([pad([0])], [1]);
  assert.equal(reader.sample([pad()], [1]), 0);
});

test('all four right-stick directions give separate digital C inputs', () => {
  const reader = new N64Reader();
  reader.sample([pad()], []);
  const inputs: number[] = [];
  for (const [x, y] of [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
  ] as const) {
    reader.sample([pad([], [0, 0, x, y])], inputs);
    const code = reader.sample([pad([], [0, 0, 0.1, -0.1])], inputs);
    assert.ok(code !== undefined);
    inputs.push(code);
  }
  assert.deepEqual(inputs, [16, 17, 18, 19]);
});

test('a chord or diagonal discards the entire press, including its release tail', () => {
  for (const invalid of [pad([0, 2]), pad([1]), pad([0], [0, 0, -1, 0]), pad([], [0, 0, 1, 1])]) {
    const reader = new N64Reader();
    for (const value of [pad(), pad([0]), invalid, pad([0]), pad()]) {
      assert.equal(reader.sample([value], []), undefined);
    }
    assert.match(reader.hint, /one button/);
  }
});

test('left stick, D-pad and Home are reserved and never become C inputs', () => {
  const reader = new N64Reader();
  reader.sample([pad()], []);
  for (const value of [pad([12]), pad([16]), pad([], [-1, 0, 0, 0])]) {
    reader.sample([value], []);
    assert.match(reader.hint, /D-pad/);
    assert.equal(reader.sample([pad()], []), undefined);
  }
});

test('only one connected standard 045e:028e pad can finish a press', () => {
  const firefox = '045e-028e-Microsoft X-Box 360 pad';
  const reader = new N64Reader();
  reader.sample([null, pad()], []);
  for (const invalid of [
    [null],
    [pad([], undefined, { connected: false })],
    [pad(), pad()],
    [pad([], undefined, { id: 'Xbox 360 Controller' })],
    [pad([], undefined, { mapping: '' })],
    [pad([], undefined, { index: 3 })],
  ]) {
    reader.sample([pad([9])], []);
    assert.equal(reader.sample(invalid, []), undefined);
    assert.ok(reader.hint);
    assert.equal(reader.sample([pad()], []), undefined);
  }
  reader.sample([pad([9], undefined, { id: firefox })], []);
  assert.equal(reader.sample([pad([], undefined, { id: firefox })], []), 9);
});
