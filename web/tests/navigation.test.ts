import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nearest, type Box } from '../src/navigation.js';

test('D-pad navigation follows rows and columns after cards wrap', () => {
  const cards: Box[] = [
    { left: 0, top: 0, width: 120, height: 90 },
    { left: 140, top: 0, width: 120, height: 90 },
    { left: 0, top: 110, width: 120, height: 90 },
    { left: 140, top: 110, width: 120, height: 90 },
  ];
  const first = cards[0]!;
  assert.equal(
    nearest(first, cards, 'right', (item) => item),
    cards[1],
  );
  assert.equal(
    nearest(first, cards, 'down', (item) => item),
    cards[2],
  );
  assert.equal(
    nearest(cards[3]!, cards, 'up', (item) => item),
    cards[1],
  );
  assert.equal(
    nearest(first, cards, 'left', (item) => item),
    undefined,
  );
});

test('focus prefers a control directly ahead over a diagonal shortcut', () => {
  const origin = { left: 200, top: 100, width: 100, height: 40 };
  const diagonal = { left: 310, top: 250, width: 100, height: 40 };
  const ahead = { left: 450, top: 100, width: 100, height: 40 };
  assert.equal(
    nearest(origin, [origin, diagonal, ahead], 'right', (item) => item),
    ahead,
  );
});
