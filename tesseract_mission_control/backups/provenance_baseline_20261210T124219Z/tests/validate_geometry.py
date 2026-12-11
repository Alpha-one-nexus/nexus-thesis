#!/usr/bin/env python3
"""MC-006: Independent NEXUS geometry, identity and topology validator."""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "web" / "public" / "data"

def load(name):
    return json.loads((DATA / name).read_text())

geometry = load("geometry_static.json")
mapping = load("identity_mapping_v0.1.json")
cells = load("cell_registry.json")
registry = load("node_registry.json")
topology = load("topology_v0.1.json")

vertices = geometry["vertices"]
edges = geometry["edges"]
faces = geometry["square_faces"]
cubic_cells = geometry["cubic_cells"]
mappings = mapping["mappings"]
registered_cells = cells["cells"]
nodes = registry["nodes"]
links = topology["links"]

checks = []

def check(name, condition, detail=""):
    checks.append((name, bool(condition), detail))

def fail_if(condition, message):
    if condition:
        raise ValueError(message)

def canonical_pair(a, b):
    return tuple(sorted((a, b)))

def rotate4(vector, angles):
    """Apply XY, XZ, XW, YZ, YW, ZW rotations in that order."""
    v = list(vector)
    planes = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    for (i, j), degrees in zip(planes, angles):
        theta = math.radians(degrees)
        c, s = math.cos(theta), math.sin(theta)
        a, b = v[i], v[j]
        v[i] = c * a - s * b
        v[j] = s * a + c * b
    return v

def norm(v):
    return math.sqrt(sum(x * x for x in v))

def distance(a, b):
    return norm([x - y for x, y in zip(a, b)])

def project4(vector):
    denominator = 3.5 - vector[3]
    if denominator <= 0:
        raise ValueError("Perspective projection pole reached")
    scale = 2.5 / denominator
    result = [vector[0] * scale, vector[1] * scale, vector[2] * scale]
    if not all(math.isfinite(x) for x in result):
        raise ValueError("Non-finite projected coordinate")
    return result

# 1. Source geometry structure
check("16 four-dimensional vertices",
      len(vertices) == 16 and all(len(v) == 4 for v in vertices))

expected_vertices = {
    tuple(1.0 if bits & (1 << axis) else -1.0 for axis in range(4))
    for bits in range(16)
}
check("Vertex coordinates form a complete tesseract",
      {tuple(v) for v in vertices} == expected_vertices)

expected_edges = set()
for i, a in enumerate(vertices):
    for j in range(i + 1, len(vertices)):
        b = vertices[j]
        if sum(x != y for x, y in zip(a, b)) == 1:
            expected_edges.add((i, j))

actual_edges = {canonical_pair(*e) for e in edges}
check("32 unique tesseract edges",
      len(edges) == 32 and len(actual_edges) == 32)
check("Edges match one-coordinate adjacency",
      actual_edges == expected_edges)

# 2. Derive all eight boundary cells directly from coordinates
axis_names = ["X", "Y", "Z", "W"]
derived_cells = {}

for axis, axis_name in enumerate(axis_names):
    for side in (-1, 1):
        indices = [
            i for i, vertex in enumerate(vertices)
            if vertex[axis] == float(side)
        ]
        derived_cells[(axis, side)] = indices

check("Eight independently derived boundary cells",
      len(derived_cells) == 8 and
      all(len(indices) == 8 for indices in derived_cells.values()))

cell_by_id = {c["cell_id"]: c for c in registered_cells}
check("Cell registry contains eight unique cells",
      len(registered_cells) == 8 and len(cell_by_id) == 8)

for cell in registered_cells:
    axis = cell["axis_index"]
    side = cell["side"]
    key = (axis, side)
    expected_id = f"TESSIE-CELL-{axis * 2 + (2 if side == 1 else 1):02d}"
    valid = (
        0 <= axis < 4
        and side in (-1, 1)
        and cell["axis"] == axis_names[axis]
        and cell["cell_id"] == expected_id
        and cell["vertex_indices"] == derived_cells.get(key)
        and cell["vertex_count"] == 8
    )
    check(f"Cell registry {cell['cell_id']} matches source geometry", valid)

# Cross-check the eight cubic-cell index sets in geometry_static.json
registry_cell_sets = {
    frozenset(c["vertex_indices"]) for c in registered_cells
}
geometry_cell_sets = {frozenset(c) for c in cubic_cells}
check("Eight cubic-cell sets match cell registry",
      len(cubic_cells) == 8 and
      len(geometry_cell_sets) == 8 and
      geometry_cell_sets == registry_cell_sets)

# 3. Identity mapping independently checked against derived cells
node_by_id = {n["node_id"]: n for n in nodes}
check("Eight unique registered nodes",
      len(nodes) == 8 and len(node_by_id) == 8)
check("Mapping status remains pending independent validation",
      mapping["record_status"] == "DERIVED_PENDING_INDEPENDENT_VALIDATION")

seen_nodes = set()
for item in mappings:
    node_id = item["node_id"]
    axis = item["axis_index"]
    facet = item["facet"]
    side = 1 if facet.startswith("+") else -1
    expected_cell = (
        f"TESSIE-CELL-{axis * 2 + (2 if side == 1 else 1):02d}"
        if 0 <= axis < 4 else None
    )
    valid = (
        node_id not in seen_nodes
        and node_id in node_by_id
        and 0 <= axis < 4
        and item["vertex_indices"] == derived_cells.get((axis, side))
        and item["cell_id"] == expected_cell
        and item["boundary"] == f"{axis_names[axis]} = {side:+d}"
        and item["agent_name"] == node_by_id[node_id]["agent_name"]
        and item["facet"] == node_by_id[node_id]["facet"]
        and node_by_id[node_id]["runtime_status"] == "SIMULATED"
        and node_by_id[node_id]["operating_state"] == "INDEPENDENT"
    )
    check(f"Identity mapping {node_id} independently matches geometry", valid)
    seen_nodes.add(node_id)

check("All eight nodes mapped exactly once",
      seen_nodes == set(node_by_id))

# 4. Square-face structural checks
# Face indices are treated as an unordered set, not perimeter order.
face_checks = []

for face in faces:
    valid = len(face) == 4 and len(set(face)) == 4
    valid = valid and all(0 <= i < len(vertices) for i in face)

    if valid:
        face_vertices = [vertices[i] for i in face]
        face_edge_set = {
            edge for edge in actual_edges
            if edge[0] in face and edge[1] in face
        }

        face_degrees = {i: 0 for i in face}
        for a, b in face_edge_set:
            face_degrees[a] += 1
            face_degrees[b] += 1

        distances = sorted(
            distance(face_vertices[i], face_vertices[j])
            for i in range(4)
            for j in range(i + 1, 4)
        )

        expected_distances = sorted([2.0] * 4 + [math.sqrt(8.0)] * 2)

        valid = (
            len(face_edge_set) == 4
            and all(degree == 2 for degree in face_degrees.values())
            and all(
                math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-10)
                for a, b in zip(distances, expected_distances)
            )
        )

    face_checks.append(valid)

check("24 square faces independently form valid four-edge cycles",
      len(faces) == 24 and all(face_checks))

# 5. Topology: K8 with four opposite pairs removed
node_ids = set(node_by_id)
opposites = {
    canonical_pair(*pair) for pair in topology["opposite_pairs"]
}
actual_links = [canonical_pair(*link) for link in links]
link_set = set(actual_links)

check("Four unique opposite pairs",
      len(opposites) == 4 and len(topology["opposite_pairs"]) == 4)
check("24 unique undirected topology links",
      len(links) == 24 and len(link_set) == 24)
check("No self-links or unknown node references",
      all(a != b and a in node_ids and b in node_ids
          for a, b in actual_links))
check("No opposite-pair links",
      link_set.isdisjoint(opposites))

expected_topology = {
    canonical_pair(a, b)
    for a in node_ids for b in node_ids
    if a != b and canonical_pair(a, b) not in opposites
}
check("Topology equals K8 minus opposite pairs",
      link_set == expected_topology)

degree = {node_id: 0 for node_id in node_ids}
neighbors = {node_id: set() for node_id in node_ids}
for a, b in actual_links:
    if a in degree and b in degree:
        degree[a] += 1
        degree[b] += 1
        neighbors[a].add(b)
        neighbors[b].add(a)

check("Every node has degree six",
      all(value == 6 for value in degree.values()))
check("Declared degree table matches calculated degree",
      topology["degree_by_node"] == degree)
check("Declared neighbor table matches calculated neighbors",
      {k: set(v) for k, v in topology["neighbors"].items()} == neighbors)
check("Collective mode remains disabled",
      registry["collective_mode"] is False)

# 6. Independent 4D rotation invariants
test_vectors = [
    [1.0, 2.0, -3.0, 0.5],
    [-2.0, 0.25, 1.5, -1.0],
    [0.0, 0.0, 0.0, 0.0],
    [1.0, -1.0, 1.0, -1.0],
]
angle_sets = [
    [0, 0, 0, 0, 0, 0],
    [90, 0, 0, 0, 0, 0],
    [13, 27, 41, 59, 73, 89],
    [259, 188, 17, 121, 43, 311],
]

rotation_ok = True
for angles in angle_sets:
    rotated = [rotate4(v, angles) for v in test_vectors]
    for original, transformed in zip(test_vectors, rotated):
        if not math.isclose(norm(original), norm(transformed),
                            rel_tol=1e-10, abs_tol=1e-10):
            rotation_ok = False
    for i in range(len(test_vectors)):
        for j in range(i + 1, len(test_vectors)):
            if not math.isclose(
                distance(test_vectors[i], test_vectors[j]),
                distance(rotated[i], rotated[j]),
                rel_tol=1e-10, abs_tol=1e-10
            ):
                rotation_ok = False

check("4D rotations preserve norms and pairwise distances",
      rotation_ok)

# 7. Projection validity for all tesseract vertices and test rotations
projection_ok = True
for angles in angle_sets:
    for vertex in vertices:
        try:
            projected = project4(rotate4(vertex, angles))
            if len(projected) != 3:
                projection_ok = False
        except (ValueError, OverflowError):
            projection_ok = False

check("Perspective projection remains finite for tested geometry",
      projection_ok)

# Report
passed = sum(1 for _, ok, _ in checks if ok)
failed = len(checks) - passed

lines = [
    "NEXUS MISSION CONTROL — MC-006 VALIDATION",
    "Independent geometry / identity / topology / rotation checks",
    "",
]
for name, ok, detail in checks:
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if detail:
        lines.append(f"       {detail}")

lines += [
    "",
    f"RESULT: {passed}/{len(checks)} checks passed; {failed} failed.",
    "Scope: structural and mathematical software checks only.",
    "This report does not establish physical or scientific validity of N-RAP.",
]
report = "\n".join(lines) + "\n"

print(report)
report_path = ROOT / "reports" / "MC-006-validation.txt"
report_path.write_text(report)
print(f"Report written: {report_path.relative_to(ROOT)}")

if failed:
    sys.exit(1)
