/**
 * MC-013 — deterministic 4D transformation engine.
 *
 * Independent of Three.js and the browser renderer.
 * Rotation order intentionally matches Mission Control's existing renderer.
 */

export const PLANE_ORDER = Object.freeze([
  Object.freeze(['XY', 0, 1]),
  Object.freeze(['XZ', 0, 2]),
  Object.freeze(['XW', 0, 3]),
  Object.freeze(['YZ', 1, 2]),
  Object.freeze(['YW', 1, 3]),
  Object.freeze(['ZW', 2, 3])
]);

export const PROJECTION_W_POLE = 3.5;
export const PROJECTION_DISTANCE = 2.5;

function assert(condition, message) {
  if (!condition) throw new TypeError(message);
}

function validateVector4(vector) {
  assert(Array.isArray(vector) && vector.length === 4,
    'Expected a four-coordinate vector [X, Y, Z, W].');
  assert(vector.every(Number.isFinite),
    'All four vector coordinates must be finite numbers.');
}

function normalizeAngles(angles = {}) {
  assert(angles !== null && typeof angles === 'object' && !Array.isArray(angles),
    'Angles must be supplied as an object keyed by plane name.');

  const knownPlanes = new Set(PLANE_ORDER.map(([name]) => name));
  for (const name of Object.keys(angles)) {
    assert(knownPlanes.has(name), `Unknown rotation plane: ${name}`);
  }

  const normalized = {};
  for (const [name] of PLANE_ORDER) {
    const value = angles[name] ?? 0;
    assert(Number.isFinite(value), `Angle ${name} must be a finite number.`);
    normalized[name] = value;
  }
  return normalized;
}

/**
 * Apply all six plane rotations in canonical renderer order.
 * Angles are degrees. Each rotation acts on the result of the previous one.
 */
export function rotate4(vector, angles = {}) {
  validateVector4(vector);
  const values = normalizeAngles(angles);
  const output = [...vector];

  for (const [name, i, j] of PLANE_ORDER) {
    const radians = values[name] * Math.PI / 180;
    const cosine = Math.cos(radians);
    const sine = Math.sin(radians);
    const x = output[i];
    const y = output[j];

    output[i] = cosine * x - sine * y;
    output[j] = sine * x + cosine * y;
  }

  assert(output.every(Number.isFinite),
    'The transformed vector contains a non-finite coordinate.');
  return output;
}

/**
 * Perspective projection from 4D into 3D.
 * Returns diagnostics as well as the projected coordinates.
 */
export function project4(vector) {
  validateVector4(vector);

  const denominator = PROJECTION_W_POLE - vector[3];
  assert(denominator > 0,
    'Projection is undefined at or beyond the W = 3.5 pole.');

  const scale = PROJECTION_DISTANCE / denominator;
  const coordinates = [
    vector[0] * scale,
    vector[1] * scale,
    vector[2] * scale
  ];

  assert(Number.isFinite(scale) && coordinates.every(Number.isFinite),
    'Projection produced a non-finite result.');

  return { coordinates, denominator, scale };
}

/**
 * Reproducible calculation record. Inputs are copied so later changes
 * to UI controls cannot mutate a previously captured result.
 */
export function calculate4DTransform(vector, angles = {}, metadata = {}) {
  validateVector4(vector);
  assert(metadata !== null && typeof metadata === 'object' && !Array.isArray(metadata),
    'Metadata must be an object.');

  const sourceId = metadata.sourceId ?? null;
  assert(sourceId === null || typeof sourceId === 'string',
    'sourceId must be a string or null.');

  const input = [...vector];
  const angleSnapshot = normalizeAngles(angles);
  const transformed4D = rotate4(input, angleSnapshot);
  const projection = project4(transformed4D);

  return {
    engine: 'NEXUS-MC013-4D',
    precision: 'IEEE-754 binary64',
    sourceId,
    rotationOrder: PLANE_ORDER.map(([name]) => name),
    input4D: input,
    anglesDegrees: angleSnapshot,
    transformed4D,
    projection3D: projection.coordinates,
    projectionDenominator: projection.denominator,
    projectionScale: projection.scale
  };
}
