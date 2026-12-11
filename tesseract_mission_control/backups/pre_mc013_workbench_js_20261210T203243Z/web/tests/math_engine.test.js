import test from 'node:test';
import assert from 'node:assert/strict';

import {
  PLANE_ORDER,
  calculate4DTransform,
  project4,
  rotate4
} from '../src/math_engine.js';

const closeTo = (actual, expected, tolerance = 1e-10) => {
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    `Expected ${actual} to be within ${tolerance} of ${expected}`
  );
};

test('canonical rotation order matches the renderer', () => {
  assert.deepEqual(
    PLANE_ORDER.map(([name]) => name),
    ['XY', 'XZ', 'XW', 'YZ', 'YW', 'ZW']
  );
});

test('zero rotations preserve a 4D vector', () => {
  assert.deepEqual(rotate4([1, -2, 3, -4]), [1, -2, 3, -4]);
});

test('a 90-degree XY rotation maps X onto positive Y', () => {
  const result = rotate4([1, 0, 0, 0], { XY: 90 });
  closeTo(result[0], 0);
  closeTo(result[1], 1);
  closeTo(result[2], 0);
  closeTo(result[3], 0);
});

test('XW rotation acts in the fourth dimension', () => {
  const result = rotate4([1, 0, 0, 0], { XW: 90 });
  closeTo(result[0], 0);
  closeTo(result[3], 1);
});

test('composite rotations follow the declared non-commutative order', () => {
  const result = rotate4([1, 0, 0, 0], {
    XY: 90,
    YZ: 90
  });
  closeTo(result[0], 0);
  closeTo(result[1], 0);
  closeTo(result[2], 1);
  closeTo(result[3], 0);
});

test('perspective projection reports its denominator and scale', () => {
  const result = project4([1, 2, 3, 1]);
  assert.deepEqual(result.coordinates, [1, 2, 3]);
  assert.equal(result.denominator, 2.5);
  assert.equal(result.scale, 1);
});

test('projection rejects the W = 3.5 pole', () => {
  assert.throws(() => project4([1, 2, 3, 3.5]), /undefined/);
});

test('projection rejects values beyond the pole', () => {
  assert.throws(() => project4([1, 2, 3, 4]), /undefined/);
});

test('invalid vectors and unknown planes are rejected', () => {
  assert.throws(() => rotate4([1, 2, 3]), /four-coordinate/);
  assert.throws(() => rotate4([1, 2, 3, Infinity]), /finite/);
  assert.throws(() => rotate4([1, 2, 3, 4], { QX: 30 }), /Unknown rotation plane/);
  assert.throws(() => rotate4([1, 2, 3, 4], { XY: NaN }), /finite number/);
});

test('calculation record preserves a captured input and its provenance', () => {
  const vector = [1, 0, 0, 0];
  const result = calculate4DTransform(
    vector,
    { XY: 90 },
    { sourceId: 'vertex-01' }
  );

  vector[0] = 99;

  assert.equal(result.engine, 'NEXUS-MC013-4D');
  assert.equal(result.precision, 'IEEE-754 binary64');
  assert.equal(result.sourceId, 'vertex-01');
  assert.deepEqual(result.input4D, [1, 0, 0, 0]);
  assert.deepEqual(result.rotationOrder, ['XY', 'XZ', 'XW', 'YZ', 'YW', 'ZW']);
  closeTo(result.transformed4D[1], 1);
  closeTo(result.projection3D[1], 1 / 1.4);
});
