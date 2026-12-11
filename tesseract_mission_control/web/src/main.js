import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { rotate4 as transformVector4, project4 as projectVector4, calculate4DTransform } from './math_engine.js';
import './style.css';

const DATA_BASE = './data/';
const PLANES = [
  ['XY', 0, 1], ['XZ', 0, 2], ['XW', 0, 3],
  ['YZ', 1, 2], ['YW', 1, 3], ['ZW', 2, 3]
];
const AXES = ['X', 'Y', 'Z', 'W'];
const angles = Object.fromEntries(PLANES.map(([name]) => [name, 0]));
const state = { auto: true, selected: null, instrumentOpen: false, lastTime: 0, frames: 0, fpsTime: 0 };

const $ = (id) => document.getElementById(id);
const viewport = $('viewport');
const status = $('data-status');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function loadJSON(filename) {
  const response = await fetch(DATA_BASE + filename);
  if (!response.ok) throw new Error(`${filename}: HTTP ${response.status}`);
  return response.json();
}

function validateData(g, nodes, topology, mapping, cells) {
  assert(g.vertices.length === 16, 'Expected 16 geometry vertices');
  assert(g.edges.length === 32, 'Expected 32 geometry edges');
  assert(g.square_faces.length === 24, 'Expected 24 square faces');
  assert(g.cubic_cells.length === 8, 'Expected 8 cubic cells');
  assert(nodes.nodes.length === 8, 'Expected 8 registered nodes');
  assert(topology.links.length === 24, 'Expected 24 topology links');
  assert(cells.cells.length === 8, 'Expected 8 registered cells');
  assert(mapping.mappings.length === 8, 'Expected 8 identity mappings');
  assert(mapping.record_status === 'DERIVED_PENDING_INDEPENDENT_VALIDATION',
    'Unexpected identity mapping validation status');

  for (const v of g.vertices) {
    assert(Array.isArray(v) && v.length === 4 && v.every(Number.isFinite),
      'Invalid 4D vertex');
  }
  for (const edge of g.edges) {
    assert(edge.length === 2 && edge.every(i => Number.isInteger(i) && i >= 0 && i < 16),
      'Invalid geometry edge index');
  }

  const nodeIds = new Set(nodes.nodes.map(n => n.node_id));
  assert(nodeIds.size === 8, 'Duplicate registered node ID');
  for (const [a, b] of topology.links) {
    assert(nodeIds.has(a) && nodeIds.has(b) && a !== b, 'Invalid topology link');
  }
  for (const m of mapping.mappings) {
    assert(nodeIds.has(m.node_id), `Unregistered mapping node ${m.node_id}`);
    assert(cells.cells.some(c => c.cell_id === m.cell_id), `Unknown cell ${m.cell_id}`);
    assert(m.vertex_indices.length === 8, `Invalid cell membership for ${m.node_id}`);
  }
}

function rotate4(v) {
  return transformVector4(v, angles);
}

function project4(v) {
  const result = projectVector4(v);
  return new THREE.Vector3(...result.coordinates);
}

function average4(vertices, indices) {
  const center = [0, 0, 0, 0];
  for (const index of indices) {
    for (let k = 0; k < 4; k++) center[k] += vertices[index][k];
  }
  return center.map(x => x / indices.length);
}

// Recover the perimeter of each square from the authoritative edge list.
// square_faces is treated as a set of four vertices, not assumed to be ordered.
function faceVertexOrder(face) {
  assert(face.length === 4, 'A square face must contain four vertices');

  const members = new Set(face);
  const adjacency = new Map(face.map(index => [index, []]));

  for (const [a, b] of geometryData.edges) {
    if (members.has(a) && members.has(b)) {
      adjacency.get(a).push(b);
      adjacency.get(b).push(a);
    }
  }

  for (const [vertex, neighbors] of adjacency) {
    assert(neighbors.length === 2,
      `Invalid square perimeter at vertex ${vertex}`);
  }

  const start = face[0];
  const order = [start];
  let previous = start;
  let current = [...adjacency.get(start)].sort((a, b) => a - b)[0];
  order.push(current);

  while (order.length < 4) {
    const next = adjacency.get(current).find(index => index !== previous);
    assert(next !== undefined, 'Could not recover square perimeter');
    previous = current;
    current = next;
    if (current !== start) order.push(current);
    else break;
  }

  assert(order.length === 4, 'Square perimeter did not contain four vertices');
  assert(adjacency.get(order[3]).includes(start),
    'Square perimeter does not close');

  return order;
}

function buildFaceTriangles(projected) {
  const positions = [];

  for (const face of geometryData.square_faces) {
    const order = faceVertexOrder(face);

    // Two triangles represent each projected quadrilateral.
    const triangles = [
      [order[0], order[1], order[2]],
      [order[0], order[2], order[3]]
    ];

    for (const triangle of triangles) {
      for (const index of triangle) {
        positions.push(...projected[index].toArray());
      }
    }
  }

  return positions;
}

function lineObject(color, opacity = 1) {
  const geometry = new THREE.BufferGeometry();
  const material = new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity });
  const line = new THREE.LineSegments(geometry, material);
  return line;
}

let scene, camera, renderer, controls, geometryData, nodeData, topologyData;
let mappingData, cellData, sourceVertices, nodeObjects = new Map();
let geometryLines, networkLines, vertexPoints, nodeGroup, surfaceMesh;

function buildScene() {
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x080d18);

  camera = new THREE.PerspectiveCamera(48, 1, 0.01, 100);
  camera.position.set(4.8, 3.4, 5.8);

  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  viewport.appendChild(renderer.domElement);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.minDistance = 2.8;
  controls.maxDistance = 16;

  scene.add(new THREE.AmbientLight(0xffffff, 1.5));
  const light = new THREE.DirectionalLight(0xc4e5ff, 2.0);
  light.position.set(4, 6, 5);
  scene.add(light);

  const grid = new THREE.GridHelper(8, 16, 0x29405c, 0x17283d);
  grid.position.y = -1.8;
  scene.add(grid);

  // Translucent projected square faces form the visible Tesseract shell.
  surfaceMesh = new THREE.Mesh(
    new THREE.BufferGeometry(),
    new THREE.MeshBasicMaterial({
      color: 0x28b9df,
      transparent: true,
      opacity: 0.105,
      side: THREE.DoubleSide,
      depthWrite: false
    })
  );
  surfaceMesh.renderOrder = 1;
  scene.add(surfaceMesh);

  geometryLines = lineObject(0x6b9bc8, 0.95);
  networkLines = lineObject(0xe2b86d, 0.85);
  geometryLines.renderOrder = 2;
  networkLines.renderOrder = 3;
  scene.add(geometryLines, networkLines);

  const pointGeometry = new THREE.BufferGeometry();
  pointGeometry.setAttribute('position', new THREE.Float32BufferAttribute(
    sourceVertices.flatMap(v => project4(v).toArray()), 3
  ));
  vertexPoints = new THREE.Points(pointGeometry,
    new THREE.PointsMaterial({ color: 0xb6d8f5, size: 0.055, sizeAttenuation: true }));
  vertexPoints.renderOrder = 4;
  scene.add(vertexPoints);

  nodeGroup = new THREE.Group();
  scene.add(nodeGroup);

  const sphereGeometry = new THREE.SphereGeometry(0.105, 20, 14);
  for (const node of nodeData.nodes) {
    const material = new THREE.MeshStandardMaterial({
      color: node.node_id === 'N05' ? 0x66d8e9 : 0x7ca8df,
      emissive: node.node_id === 'N05' ? 0x123f4a : 0x142b48,
      roughness: 0.38,
      metalness: 0.12
    });
    const marker = new THREE.Mesh(sphereGeometry, material);
    marker.userData.nodeId = node.node_id;
    nodeGroup.add(marker);
    nodeObjects.set(node.node_id, marker);
  }

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  renderer.domElement.addEventListener('pointerdown', (event) => {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects([...nodeObjects.values()]);
    if (hits.length) selectNode(hits[0].object.userData.nodeId);
  });

  resize();
  window.addEventListener('resize', resize);

  if ('ResizeObserver' in window) {
    const viewportObserver = new ResizeObserver(() => resize());
    viewportObserver.observe(viewport);
  }

  updateGeometry();
}

function resize() {
  if (!renderer) return;
  const width = Math.max(1, viewport.clientWidth);
  const height = Math.max(1, viewport.clientHeight);
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
}

function updateGeometry() {
  const rotated = sourceVertices.map(rotate4);
  const projected = rotated.map(project4);

  const faceGeometry = new THREE.BufferGeometry();
  faceGeometry.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(buildFaceTriangles(projected), 3)
  );
  faceGeometry.computeVertexNormals();
  surfaceMesh.geometry.dispose();
  surfaceMesh.geometry = faceGeometry;

  const edgePositions = [];
  for (const [a, b] of geometryData.edges) {
    edgePositions.push(...projected[a].toArray(), ...projected[b].toArray());
  }
  geometryLines.geometry.dispose();
  geometryLines.geometry = new THREE.BufferGeometry();
  geometryLines.geometry.setAttribute('position',
    new THREE.Float32BufferAttribute(edgePositions, 3));

  const projectedVertices = projected.flatMap(v => v.toArray());
  vertexPoints.geometry.dispose();
  vertexPoints.geometry = new THREE.BufferGeometry();
  vertexPoints.geometry.setAttribute('position',
    new THREE.Float32BufferAttribute(projectedVertices, 3));

  const mappingById = new Map(mappingData.mappings.map(m => [m.node_id, m]));
  const positions = new Map();

  for (const node of nodeData.nodes) {
    const mapping = mappingById.get(node.node_id);
    const center4 = average4(sourceVertices, mapping.vertex_indices);
    const position = project4(rotate4(center4));
    positions.set(node.node_id, position);
    nodeObjects.get(node.node_id).position.copy(position);
  }

  const networkPositions = [];
  for (const [a, b] of topologyData.links) {
    networkPositions.push(...positions.get(a).toArray(), ...positions.get(b).toArray());
  }
  networkLines.geometry.dispose();
  networkLines.geometry = new THREE.BufferGeometry();
  networkLines.geometry.setAttribute('position',
    new THREE.Float32BufferAttribute(networkPositions, 3));
}

function buildNodeList() {
  const list = $('node-list');
  list.replaceChildren();
  for (const node of nodeData.nodes) {
    const button = document.createElement('button');
    button.className = 'node-button';
    button.dataset.nodeId = node.node_id;
    button.innerHTML = `<strong>${node.agent_name}</strong><small>${node.node_id} · ${node.facet}</small>`;
    button.addEventListener('click', () => selectNode(node.node_id));
    list.appendChild(button);
  }
  selectNode('N05');
}

function selectNode(id) {
  state.selected = id;
  const node = nodeData.nodes.find(n => n.node_id === id);
  const mapping = mappingData.mappings.find(m => m.node_id === id);
  if (!node || !mapping) return;

  for (const button of document.querySelectorAll('.node-button')) {
    button.classList.toggle('selected', button.dataset.nodeId === id);
  }
  for (const [nodeId, marker] of nodeObjects) {
    const selected = nodeId === id;
    marker.scale.setScalar(selected ? 1.65 : 1);
    marker.material.emissiveIntensity = selected ? 1.8 : 1;
  }

  $('node-detail').innerHTML = `
    <strong>${node.agent_name}</strong> · ${node.node_id}<br>
    Facet: ${node.facet}<br>
    Cell: ${mapping.cell_id}<br>
    Boundary: ${mapping.boundary}<br>
    Runtime: ${node.runtime_status}<br>
    Operating state: ${node.operating_state}<br>
    Mapping: ${mappingData.record_status}
  `;
}

function buildSurfaceToggle() {
  const heading = document.querySelector('.viewport-panel .panel-heading');
  if (!heading) {
    console.warn('Surface toggle host not found; faces remain visible');
    return;
  }

  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'surface-toggle active';
  button.textContent = 'Faces: ON';
  button.setAttribute('aria-pressed', 'true');
  button.title = 'Show or hide the projected square faces';

  button.addEventListener('click', () => {
    surfaceMesh.visible = !surfaceMesh.visible;
    button.textContent = `Faces: ${surfaceMesh.visible ? 'ON' : 'OFF'}`;
    button.classList.toggle('active', surfaceMesh.visible);
    button.setAttribute('aria-pressed', String(surfaceMesh.visible));
  });

  heading.appendChild(button);

  const expandButton = document.createElement('button');
  expandButton.type = 'button';
  expandButton.className = 'viewport-expand';
  expandButton.textContent = 'Expand view';
  expandButton.setAttribute('aria-label', 'Expand geometry viewport');
  expandButton.setAttribute('aria-pressed', 'false');

  const setExpanded = (expanded) => {
    const panel = document.querySelector('.viewport-panel');
    panel.classList.toggle('expanded', expanded);
    document.body.classList.toggle('viewport-expanded', expanded);
    expandButton.textContent = expanded ? 'Return to dashboard' : 'Expand view';
    expandButton.setAttribute('aria-label',
      expanded ? 'Return to dashboard layout' : 'Expand geometry viewport');
    expandButton.setAttribute('aria-pressed', String(expanded));
    requestAnimationFrame(resize);
  };

  expandButton.addEventListener('click', () => {
    const expanded = !document.querySelector('.viewport-panel')
      .classList.contains('expanded');
    setExpanded(expanded);
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' &&
        document.querySelector('.viewport-panel').classList.contains('expanded')) {
      setExpanded(false);
    }
  });

  heading.appendChild(expandButton);
}

function buildRotationControls() {
  const host = $('rotation-controls');
  for (const [name] of PLANES) {
    const row = document.createElement('label');
    row.className = 'control-row';
    row.innerHTML = `<span>${name}</span>
      <input type="range" min="-180" max="180" step="0.1" value="0" aria-label="${name} rotation">
      <output>0°</output>`;
    const input = row.querySelector('input');
    const output = row.querySelector('output');
    input.addEventListener('input', () => {
      angles[name] = Number(input.value);
      output.value = `${input.value}°`;
      updateGeometry();
      updateTransformReadout();
    });
    host.appendChild(row);
  }

  $('auto-rotate').addEventListener('click', () => {
    state.auto = !state.auto;
    $('auto-rotate').textContent = `Auto rotation: ${state.auto ? 'ON' : 'OFF'}`;
    $('auto-rotate').classList.toggle('active', state.auto);
    updateTransformReadout();
  });

  $('reset-rotation').addEventListener('click', () => {
    for (const [name] of PLANES) angles[name] = 0;
    [...host.querySelectorAll('input')].forEach(input => input.value = '0');
    [...host.querySelectorAll('output')].forEach(output => output.value = '0°');
    updateGeometry();
    updateTransformReadout();
  });
}

function updateTransformReadout() {
  const values = PLANES.map(([name]) =>
    `${name} ${angles[name].toFixed(1)}°`
  );
  $('transform-readout').textContent =
    `ENGINE ACTIVE · ${state.auto ? 'AUTO' : 'MANUAL'} · ${values.join('  ·  ')}`;
}

function setInstrumentOpen(open) {
  state.instrumentOpen = Boolean(open);
  $('instrument-transform').hidden = !state.instrumentOpen;
  $('launch-transform').setAttribute('aria-expanded', String(state.instrumentOpen));
  $('launch-transform').querySelector('.instrument-launcher-arrow').textContent =
    state.instrumentOpen ? 'OPENED ↓' : 'OPEN ↗';

  if (state.instrumentOpen) {
    $('close-transform').focus();
  } else {
    $('launch-transform').focus();
  }
}

function buildInstrumentControls() {
  $('launch-transform').addEventListener('click', () => setInstrumentOpen(true));
  $('close-transform').addEventListener('click', () => setInstrumentOpen(false));
  updateTransformReadout();
}


function freezeSnapshot(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const child of Object.values(value)) freezeSnapshot(child);
  }
  return value;
}

function formatVector(values) {
  return `[${values.map(value => Number(value).toFixed(6)).join(', ')}]`;
}

function buildWorkbenchControls() {
  const vertexSelect = $('workbench-vertex');
  const sourceReadout = $('workbench-source');
  const angleHost = $('workbench-angles');
  const resultReadout = $('workbench-result');
  const applyButton = $('apply-workbench');
  let calculationRecord = null;

  function invalidateResult(message = 'INPUTS CHANGED · CALCULATE TO CREATE A NEW RECORD') {
    calculationRecord = null;
    applyButton.disabled = true;
    resultReadout.textContent = message;
  }

  function updateSourceReadout() {
    const index = Number(vertexSelect.value);
    const vertex = sourceVertices[index];
    sourceReadout.textContent = vertex
      ? `geometry_static.json · vertices[${index}] · ${formatVector(vertex)}`
      : 'No registered source vertex selected.';
  }

  for (let index = 0; index < sourceVertices.length; index++) {
    const option = document.createElement('option');
    option.value = String(index);
    option.textContent = `VERTEX ${String(index).padStart(2, '0')}`;
    vertexSelect.appendChild(option);
  }
  updateSourceReadout();

  for (const [name] of PLANES) {
    const row = document.createElement('label');
    row.className = 'workbench-angle-row';

    const caption = document.createElement('span');
    caption.textContent = `${name} (°)`;

    const input = document.createElement('input');
    input.type = 'number';
    input.min = '-180';
    input.max = '180';
    input.step = '0.1';
    input.value = '0';
    input.dataset.plane = name;
    input.setAttribute('aria-label', `${name} rotation in degrees`);
    input.addEventListener('input', () => invalidateResult());

    row.append(caption, input);
    angleHost.appendChild(row);
  }

  vertexSelect.addEventListener('change', () => {
    updateSourceReadout();
    invalidateResult();
  });

  $('capture-live-angles').addEventListener('click', () => {
    for (const input of angleHost.querySelectorAll('input')) {
      const liveAngle = angles[input.dataset.plane];
      const normalized = ((liveAngle + 180) % 360 + 360) % 360 - 180;
      input.value = (Math.abs(normalized) < 1e-10 ? 0 : normalized).toFixed(1);
    }
    invalidateResult('LIVE ANGLES CAPTURED · CALCULATE TO CREATE A RECORD');
  });

  $('calculate-workbench').addEventListener('click', () => {
    try {
      const index = Number(vertexSelect.value);
      const source = sourceVertices[index];
      assert(Number.isInteger(index) && source, 'Select a registered geometry vertex.');

      const capturedAngles = {};
      for (const input of angleHost.querySelectorAll('input')) {
        const raw = input.value.trim();
        const value = Number(raw);
        assert(raw !== '' && Number.isFinite(value),
          `${input.dataset.plane} must be a finite number.`);
        assert(value >= -180 && value <= 180,
          `${input.dataset.plane} must be between -180° and 180°.`);
        capturedAngles[input.dataset.plane] = value;
      }

      const record = calculate4DTransform(source, capturedAngles, {
        sourceId: `geometry_static.json#/vertices/${index}`
      });

      calculationRecord = freezeSnapshot(record);
      applyButton.disabled = false;

      resultReadout.textContent = [
        'CALCULATION COMPLETE · NOT APPLIED',
        `ENGINE: ${record.engine}`,
        `PRECISION: ${record.precision}`,
        `SOURCE: ${record.sourceId}`,
        `INPUT 4D: ${formatVector(record.input4D)}`,
        `ROTATION ORDER: ${record.rotationOrder.join(' → ')}`,
        `ANGLES: ${record.rotationOrder.map(name =>
          `${name} ${record.anglesDegrees[name].toFixed(1)}°`).join(' · ')}`,
        `TRANSFORMED 4D: ${formatVector(record.transformed4D)}`,
        `PROJECTION DENOMINATOR: ${record.projectionDenominator.toFixed(9)}`,
        `PROJECTION SCALE: ${record.projectionScale.toFixed(9)}`,
        `PROJECTED 3D: ${formatVector(record.projection3D)}`,
        'SCENE STATUS: UNCHANGED · USE APPLY TO SCENE TO TRANSFER ANGLES'
      ].join('\n');
    } catch (error) {
      invalidateResult(`CALCULATION REJECTED · ${error.message}`);
    }
  });

  applyButton.addEventListener('click', () => {
    if (!calculationRecord) return;

    for (const [name] of PLANES) {
      angles[name] = calculationRecord.anglesDegrees[name];
    }

    const liveInputs = [...$('rotation-controls').querySelectorAll('input')];
    const liveOutputs = [...$('rotation-controls').querySelectorAll('output')];

    PLANES.forEach(([name], index) => {
      if (liveInputs[index]) liveInputs[index].value = String(angles[name]);
      if (liveOutputs[index]) liveOutputs[index].value = `${angles[name].toFixed(1)}°`;
    });

    state.auto = false;
    $('auto-rotate').textContent = 'Auto rotation: OFF';
    $('auto-rotate').classList.remove('active');

    updateGeometry();
    updateTransformReadout();
    resultReadout.textContent += '\n\nAPPLIED TO LIVE SCENE · AUTO ROTATION DISABLED';
  });

  function setWorkbenchOpen(open) {
    const isOpen = Boolean(open);
    $('instrument-workbench').hidden = !isOpen;
    $('launch-workbench').setAttribute('aria-expanded', String(isOpen));
    $('launch-workbench').querySelector('.instrument-launcher-arrow').textContent =
      isOpen ? 'OPENED ↓' : 'OPEN ↗';

    if (isOpen) $('close-workbench').focus();
    else $('launch-workbench').focus();
  }

  $('launch-workbench').addEventListener('click', () => setWorkbenchOpen(true));
  $('close-workbench').addEventListener('click', () => setWorkbenchOpen(false));
}

function showDataStatus() {
  const entries = [
    ['Geometry', `${geometryData.vertices.length} vertices / ${geometryData.edges.length} edges`, 'loaded'],
    ['Identity registry', `${nodeData.nodes.length} registered nodes`, 'loaded'],
    ['Topology', `${topologyData.links.length} registered links`, 'loaded'],
    ['Cell registry', `${cellData.cells.length} cells`, 'loaded'],
    ['Identity mapping', mappingData.record_status, 'pending'],
    ['Collective mode', String(nodeData.collective_mode), nodeData.collective_mode ? 'simulated' : 'disabled'],
    ['Runtime declaration', 'All nodes SIMULATED', 'simulated']
  ];

  status.replaceChildren();

  for (const [label, value, state] of entries) {
    const row = document.createElement('div');
    row.className = 'status-row';

    const indicator = document.createElement('span');
    indicator.className = `status-indicator status-${state}`;
    indicator.textContent = state.toUpperCase();

    const labelNode = document.createElement('span');
    labelNode.className = 'status-label';
    labelNode.textContent = label;

    const valueNode = document.createElement('span');
    valueNode.className = 'status-value';
    valueNode.textContent = value;

    row.append(indicator, labelNode, document.createTextNode(': '), valueNode);
    status.appendChild(row);
  }
}

function animate(time) {
  if (state.lastTime && state.auto) {
    const dt = Math.min((time - state.lastTime) / 1000, 0.05);
    angles.YZ += dt * 8;
    angles.XW += dt * 11;
    updateGeometry();
    const host = $('rotation-controls');
    const names = PLANES.map(p => p[0]);
    [...host.querySelectorAll('input')].forEach((input, i) => {
      input.value = String(Math.round(angles[names[i]]));
      input.nextElementSibling.value = `${Math.round(angles[names[i]])}°`;
    });
    updateTransformReadout();
  }
  state.lastTime = time;
  controls.update();
  renderer.render(scene, camera);

  state.frames++;
  if (time - state.fpsTime > 1000) {
    $('fps').textContent = `FPS ${state.frames}`;
    state.frames = 0;
    state.fpsTime = time;
  }
}

async function main() {
  try {
    const [g, n, t, m, c] = await Promise.all([
      loadJSON('geometry_static.json'),
      loadJSON('node_registry.json'),
      loadJSON('topology_v0.1.json'),
      loadJSON('identity_mapping_v0.1.json'),
      loadJSON('cell_registry.json')
    ]);

    validateData(g, n, t, m, c);
    geometryData = g;
    nodeData = n;
    topologyData = t;
    mappingData = m;
    cellData = c;
    sourceVertices = g.vertices.map(v => [...v]);

    buildScene();
    buildNodeList();
    buildRotationControls();
    buildInstrumentControls();
    buildWorkbenchControls();
    buildSurfaceToggle();
    showDataStatus();

    $('loading').remove();
    $('render-status').textContent = 'WEBGL SCENE ACTIVE';
    renderer.setAnimationLoop(animate);
  } catch (error) {
    console.error(error);
    $('loading').textContent = `INITIALIZATION ERROR: ${error.message}`;
    $('render-status').textContent = 'VALIDATION FAILED';
    status.textContent = error.stack || error.message;
  }
}

main();
