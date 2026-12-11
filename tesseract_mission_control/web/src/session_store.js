/**
 * MC-014 — versioned local Mission Control session persistence.
 * Stores research records separately from live instrument settings.
 * No saved calculation is ever applied by this module.
 */

export const SESSION_STORAGE_KEY = 'nexus.mission-control.session';
export const SESSION_SCHEMA_VERSION = 1;
export const SESSION_HISTORY_LIMIT = 25;

export const SESSION_PLANES = Object.freeze([
  'XY', 'XZ', 'XW', 'YZ', 'YW', 'ZW'
]);

const ZERO_ANGLES = () =>
  Object.fromEntries(SESSION_PLANES.map(name => [name, 0]));

const isObject = value =>
  value !== null && typeof value === 'object' && !Array.isArray(value);

const isFiniteArray = (value, length) =>
  Array.isArray(value) &&
  value.length === length &&
  value.every(Number.isFinite);

const isTimestamp = value =>
  typeof value === 'string' &&
  Number.isFinite(Date.parse(value));

function validAngles(value, min = -180, max = 180) {
  return isObject(value) &&
    Object.keys(value).length === SESSION_PLANES.length &&
    SESSION_PLANES.every(name =>
      Number.isFinite(value[name]) &&
      value[name] >= min &&
      value[name] <= max
    );
}

export function validateCalculationRecord(record) {
  if (!isObject(record)) return false;

  if (record.engine !== 'NEXUS-MC013-4D') return false;
  if (record.precision !== 'IEEE-754 binary64') return false;

  if (
    typeof record.sourceId !== 'string' ||
    !/^geometry_static\.json#\/vertices\/(?:[0-9]|1[0-5])$/.test(record.sourceId)
  ) return false;

  if (
    !Array.isArray(record.rotationOrder) ||
    record.rotationOrder.length !== SESSION_PLANES.length ||
    !SESSION_PLANES.every((name, i) => record.rotationOrder[i] === name)
  ) return false;

  if (!isFiniteArray(record.input4D, 4)) return false;
  if (!validAngles(record.anglesDegrees)) return false;
  if (!isFiniteArray(record.transformed4D, 4)) return false;
  if (!isFiniteArray(record.projection3D, 3)) return false;

  if (
    !Number.isFinite(record.projectionDenominator) ||
    record.projectionDenominator <= 0
  ) return false;

  if (
    !Number.isFinite(record.projectionScale) ||
    record.projectionScale <= 0
  ) return false;

  return true;
}

function validEntry(entry) {
  return isObject(entry) &&
    isTimestamp(entry.calculatedAt) &&
    (entry.appliedAt === null || isTimestamp(entry.appliedAt)) &&
    validateCalculationRecord(entry.record);
}

export function createDefaultSession() {
  return {
    version: SESSION_SCHEMA_VERSION,
    updatedAt: new Date().toISOString(),
    live: {
      angles: ZERO_ANGLES(),
      auto: false,
      instrumentOpen: false
    },
    workbench: {
      open: false,
      selectedVertex: 0,
      draftAngles: ZERO_ANGLES(),
      lastCalculation: null,
      history: []
    }
  };
}

export function validateSession(value) {
  if (!isObject(value)) return false;
  if (value.version !== SESSION_SCHEMA_VERSION) return false;
  if (!isTimestamp(value.updatedAt)) return false;

  const live = value.live;
  const workbench = value.workbench;

  if (!isObject(live) || !isObject(workbench)) return false;
  if (!validAngles(live.angles, -1e9, 1e9)) return false;
  if (typeof live.auto !== 'boolean') return false;
  if (typeof live.instrumentOpen !== 'boolean') return false;

  if (typeof workbench.open !== 'boolean') return false;
  if (
    !Number.isInteger(workbench.selectedVertex) ||
    workbench.selectedVertex < 0 ||
    workbench.selectedVertex > 15
  ) return false;

  if (!validAngles(workbench.draftAngles)) return false;

  if (
    workbench.lastCalculation !== null &&
    !validEntry(workbench.lastCalculation)
  ) return false;

  if (
    !Array.isArray(workbench.history) ||
    workbench.history.length > SESSION_HISTORY_LIMIT ||
    !workbench.history.every(validEntry)
  ) return false;

  return true;
}

/**
 * Returns:
 *   empty       — no saved session exists
 *   loaded      — valid session recovered
 *   invalid     — saved data rejected; original storage left untouched
 *   unavailable — browser storage could not be accessed
 */
export function loadSession(storage = globalThis.localStorage) {
  try {
    if (!storage) return { status: 'unavailable', session: null };

    const raw = storage.getItem(SESSION_STORAGE_KEY);
    if (raw === null) {
      return { status: 'empty', session: createDefaultSession() };
    }

    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch {
      return { status: 'invalid', session: null };
    }

    if (!validateSession(parsed)) {
      return { status: 'invalid', session: null };
    }

    return { status: 'loaded', session: parsed };
  } catch {
    return { status: 'unavailable', session: null };
  }
}

export function saveSession(session, storage = globalThis.localStorage) {
  try {
    if (!storage || !validateSession(session)) return false;

    const snapshot = {
      ...session,
      updatedAt: new Date().toISOString()
    };

    storage.setItem(SESSION_STORAGE_KEY, JSON.stringify(snapshot));
    session.updatedAt = snapshot.updatedAt;
    return true;
  } catch {
    return false;
  }
}
