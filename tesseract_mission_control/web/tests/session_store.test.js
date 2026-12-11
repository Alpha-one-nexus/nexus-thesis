import test from 'node:test';
import assert from 'node:assert/strict';

import {
  SESSION_STORAGE_KEY,
  SESSION_SCHEMA_VERSION,
  createDefaultSession,
  loadSession,
  saveSession,
  validateSession,
  validateCalculationRecord
} from '../src/session_store.js';

function memoryStorage(initial = null) {
  const values = new Map();
  if (initial !== null) values.set(SESSION_STORAGE_KEY, initial);

  return {
    getItem(key) {
      return values.has(key) ? values.get(key) : null;
    },
    setItem(key, value) {
      values.set(key, String(value));
    },
    raw(key) {
      return values.get(key);
    }
  };
}

function sampleRecord() {
  return {
    engine: 'NEXUS-MC013-4D',
    precision: 'IEEE-754 binary64',
    sourceId: 'geometry_static.json#/vertices/0',
    rotationOrder: ['XY', 'XZ', 'XW', 'YZ', 'YW', 'ZW'],
    input4D: [-1, -1, -1, -1],
    anglesDegrees: {
      XY: 0, XZ: 0, XW: 45, YZ: 30, YW: 0, ZW: 0
    },
    transformed4D: [0, 0, 0, 0],
    projection3D: [0, 0, 0],
    projectionDenominator: 3,
    projectionScale: 0.833333333
  };
}

function sampleEntry() {
  return {
    calculatedAt: new Date().toISOString(),
    appliedAt: null,
    record: sampleRecord()
  };
}

test('creates a valid versioned default session', () => {
  const session = createDefaultSession();
  assert.equal(session.version, SESSION_SCHEMA_VERSION);
  assert.equal(validateSession(session), true);
  assert.equal(session.live.auto, false);
});

test('loads an empty store without writing to it', () => {
  const storage = memoryStorage();
  const result = loadSession(storage);
  assert.equal(result.status, 'empty');
  assert.equal(storage.raw(SESSION_STORAGE_KEY), undefined);
});

test('saves and restores a valid session', () => {
  const storage = memoryStorage();
  const session = createDefaultSession();
  session.workbench.lastCalculation = sampleEntry();
  session.workbench.history.push(sampleEntry());

  assert.equal(saveSession(session, storage), true);

  const restored = loadSession(storage);
  assert.equal(restored.status, 'loaded');
  assert.equal(restored.session.workbench.history.length, 1);
  assert.equal(
    restored.session.workbench.lastCalculation.record.engine,
    'NEXUS-MC013-4D'
  );
});

test('rejects malformed JSON without overwriting it', () => {
  const storage = memoryStorage('{broken-json');
  const result = loadSession(storage);
  assert.equal(result.status, 'invalid');
  assert.equal(storage.raw(SESSION_STORAGE_KEY), '{broken-json');
});

test('rejects an incompatible schema version', () => {
  const session = createDefaultSession();
  session.version = 999;
  assert.equal(validateSession(session), false);
});

test('rejects invalid angles and invalid vertex indexes', () => {
  const badAngles = createDefaultSession();
  badAngles.workbench.draftAngles.XW = 181;
  assert.equal(validateSession(badAngles), false);

  const badVertex = createDefaultSession();
  badVertex.workbench.selectedVertex = 16;
  assert.equal(validateSession(badVertex), false);
});

test('rejects malformed or untrusted calculation records', () => {
  const record = sampleRecord();
  assert.equal(validateCalculationRecord(record), true);

  record.sourceId = 'untrusted-source';
  assert.equal(validateCalculationRecord(record), false);
});

test('rejects invalid history entries and oversized history', () => {
  const invalidEntry = createDefaultSession();
  invalidEntry.workbench.history.push({
    calculatedAt: 'not-a-date',
    appliedAt: null,
    record: sampleRecord()
  });
  assert.equal(validateSession(invalidEntry), false);

  const oversized = createDefaultSession();
  oversized.workbench.history = Array.from(
    { length: 26 },
    sampleEntry
  );
  assert.equal(validateSession(oversized), false);
});

test('does not save invalid sessions', () => {
  const storage = memoryStorage();
  const session = createDefaultSession();
  session.live.angles.XY = NaN;

  assert.equal(saveSession(session, storage), false);
  assert.equal(storage.raw(SESSION_STORAGE_KEY), undefined);
});

test('handles unavailable storage safely', () => {
  assert.equal(loadSession(null).status, 'unavailable');
  assert.equal(saveSession(createDefaultSession(), null), false);
});
