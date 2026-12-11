# ARCH-001 — NEXUS Mission Control Architecture

Version: 0.1.0
Status: INITIAL ARCHITECTURE BASELINE
Date: 2026-12-08

## 1. Mission

Build a local-first, reproducible, interactive digital simulation
environment for the NEXUS Supercube and its associated research models.

## 2. Initial architecture

- Presentation: Three.js and WebGL through a browser.
- Development/build: Vite and npm.
- Simulation and data services: Python.
- Geometry source: protected NEXUS1 reference snapshot.
- Identity source: registered node, cell, and identity mapping records.
- Network source: registered Supercube topology.
- Display environment: Android browser and Termux:X11 where supported.

## 3. Separation of concerns

Geometry, identity, topology, mathematical models, simulation state,
astronomy adapters, mission governance, and rendering are separate
components with explicit data interfaces.

The renderer is a consumer of model data, not an authority that
rewrites scientific or identity records.

## 4. Geometry

The source tesseract contains 16 four-dimensional vertices,
32 edges, 24 square faces, and 8 cubic boundary cells.

Four-dimensional rotations preserve the mathematical geometry.
Projection into three-dimensional display coordinates is a visualization
operation and generally does not preserve projected distances.

## 5. Identity

Registered node IDs and geometric membership are authoritative
identifiers. Array order and screen position are not identity.

The current identity mapping remains
DERIVED_PENDING_INDEPENDENT_VALIDATION.

## 6. Runtime honesty

All eight registered nodes currently have runtime_status SIMULATED.
The registry has collective_mode false.

The initial application must not represent these entries as eight
independently executing AI runtimes.

## 7. Security and operation

- Localhost binding by default.
- No arbitrary user-supplied code execution.
- No silent mutation of protected source records.
- Versioned model inputs and explicit validation.
- Auditable state transitions.
- No external network access unless an approved data adapter requires it.

## 8. Scientific boundaries

A rendered projection is not evidence of a physical fourth spatial
dimension, propulsion, faster-than-light travel, or physical transition.

Simulation output is not empirical validation of an N-RAP hypothesis.

## 9. Initial acceptance criteria

- Load and validate the registered source datasets.
- Render the projected tesseract using WebGL.
- Display eight registered identity markers.
- Display the 24 registered network links distinctly.
- Allow camera interaction and node selection.
- Show runtime and mapping validation status honestly.
- Build successfully with the local dependency lockfile.
