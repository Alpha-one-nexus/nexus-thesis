# DATA-001 — Mission Control Data Contract

Version: 0.1.0
Status: INITIAL DATA BASELINE
Date: 2026-12-08

## 1. Protected sources

The initial browser data files are staged copies of the protected
reference snapshot. The reference snapshot and its SHA-256 manifest
remain unchanged.

## 2. Geometry schema

geometry_static.json:
- vertices: 16 four-coordinate vertices
- edges: 32 index pairs
- square_faces: 24 vertex-index collections
- cubic_cells: 8 vertex-index collections

## 3. Identity schema

node_registry.json:
- 8 registered nodes
- runtime_status currently SIMULATED
- operating_state currently INDEPENDENT
- collective_mode currently false

## 4. Cell and identity mapping

cell_registry.json defines eight boundary cells.
identity_mapping_v0.1.json associates registered node IDs with cells.

The mapping status is DERIVED_PENDING_INDEPENDENT_VALIDATION.
The application may display this proposed mapping but must not promote
its validation status.

## 5. Topology

topology_v0.1.json declares:
- 8 nodes
- 24 links
- degree 6 per node
- 4 opposite pairs

The application must render the declared links without inventing
additional connections.

## 6. Data handling

Browser files are read-only inputs to the initial renderer.
Any future edits or derived data must be stored separately, versioned,
and accompanied by provenance.
