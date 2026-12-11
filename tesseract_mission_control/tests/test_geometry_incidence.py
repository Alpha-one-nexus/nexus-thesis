"""Independent incidence and topology regression tests for NEXUS Mission Control."""

import json
import unittest
from itertools import combinations, product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "web" / "public" / "data"
AXES = "XYZW"


def load_json(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


def canonical_pair(a, b):
    return tuple(sorted((a, b)))


class GeometryIncidenceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.geometry = load_json("geometry_static.json")
        cls.cells = load_json("cell_registry.json")
        cls.mapping = load_json("identity_mapping_v0.1.json")
        cls.nodes = load_json("node_registry.json")
        cls.topology = load_json("topology_v0.1.json")

    def test_each_vertex_belongs_to_exactly_four_cubic_cells(self):
        vertices = self.geometry["vertices"]
        cells = self.geometry["cubic_cells"]

        self.assertEqual(len(vertices), 16)
        self.assertEqual(len(cells), 8)
        self.assertEqual(len({frozenset(c) for c in cells}), 8)

        incidence = [0] * len(vertices)

        for cell in cells:
            self.assertEqual(len(cell), 8)
            self.assertEqual(len(set(cell)), 8)
            for index in cell:
                self.assertGreaterEqual(index, 0)
                self.assertLess(index, len(vertices))
                incidence[index] += 1

        self.assertEqual(incidence, [4] * 16)

    def test_stored_square_faces_match_coordinate_derived_faces(self):
        vertices = self.geometry["vertices"]
        stored_faces = self.geometry["square_faces"]

        derived_faces = set()

        for fixed_axes in combinations(range(4), 2):
            for signs in product((-1, 1), repeat=2):
                fixed = dict(zip(fixed_axes, signs))
                face = frozenset(
                    index
                    for index, vertex in enumerate(vertices)
                    if all(vertex[axis] == sign
                           for axis, sign in fixed.items())
                )
                derived_faces.add(face)

        stored_sets = [frozenset(face) for face in stored_faces]

        self.assertEqual(len(derived_faces), 24)
        self.assertEqual(len(stored_faces), 24)
        self.assertEqual(len(set(stored_sets)), 24)
        self.assertTrue(all(len(face) == 4 for face in stored_sets))
        self.assertTrue(all(len(set(face)) == 4 for face in stored_faces))
        self.assertEqual(set(stored_sets), derived_faces)

    def test_each_square_face_belongs_to_exactly_two_cubic_cells(self):
        faces = self.geometry["square_faces"]
        cells = [frozenset(cell)
                 for cell in self.geometry["cubic_cells"]]
        face_sets = [frozenset(face) for face in faces]

        self.assertEqual(len(faces), 24)
        self.assertEqual(len(set(face_sets)), 24)

        incidence = [
            sum(face.issubset(cell) for cell in cells)
            for face in face_sets
        ]

        self.assertEqual(incidence, [2] * 24)

    def test_identity_facets_match_registered_geometric_cells(self):
        vertices = self.geometry["vertices"]
        registry = {
            cell["cell_id"]: cell
            for cell in self.cells["cells"]
        }
        mappings = self.mapping["mappings"]
        node_ids = {node["node_id"] for node in self.nodes["nodes"]}

        self.assertEqual(len(mappings), 8)
        self.assertEqual(len({m["node_id"] for m in mappings}), 8)
        self.assertEqual({m["node_id"] for m in mappings}, node_ids)

        for mapping in mappings:
            axis_index = mapping["axis_index"]
            facet = mapping["facet"]

            self.assertIn(axis_index, range(4))
            self.assertEqual(len(facet), 2)
            self.assertIn(facet[0], "+-")
            self.assertEqual(facet[1], AXES[axis_index])

            sign = 1 if facet[0] == "+" else -1

            expected_vertices = {
                index
                for index, vertex in enumerate(vertices)
                if vertex[axis_index] == sign
            }

            mapped_vertices = set(mapping["vertex_indices"])
            self.assertEqual(len(mapping["vertex_indices"]), 8)
            self.assertEqual(len(mapped_vertices), 8)
            self.assertEqual(mapped_vertices, expected_vertices)

            self.assertIn(mapping["cell_id"], registry)
            registered_cell = registry[mapping["cell_id"]]

            self.assertEqual(
                set(registered_cell["vertex_indices"]),
                expected_vertices,
            )
            self.assertEqual(registered_cell["axis_index"], axis_index)
            self.assertEqual(registered_cell["side"], sign)

    def test_identity_facets_derive_exact_stored_topology(self):
        mappings = self.mapping["mappings"]
        facets = {}

        for mapping in mappings:
            node_id = mapping["node_id"]
            axis_index = mapping["axis_index"]
            facet = mapping["facet"]
            sign = 1 if facet.startswith("+") else -1

            self.assertNotIn(node_id, facets)
            facets[node_id] = (axis_index, sign)

        expected_links = set()
        expected_opposites = set()

        for a, b in combinations(sorted(facets), 2):
            axis_a, sign_a = facets[a]
            axis_b, sign_b = facets[b]

            if axis_a == axis_b and sign_a != sign_b:
                expected_opposites.add(canonical_pair(a, b))
            elif axis_a != axis_b:
                expected_links.add(canonical_pair(a, b))

        stored_links = [
            canonical_pair(*pair)
            for pair in self.topology["links"]
        ]
        stored_opposites = [
            canonical_pair(*pair)
            for pair in self.topology["opposite_pairs"]
        ]

        self.assertEqual(len(expected_links), 24)
        self.assertEqual(len(expected_opposites), 4)

        self.assertEqual(len(stored_links), 24)
        self.assertEqual(len(set(stored_links)), 24)
        self.assertEqual(set(stored_links), expected_links)

        self.assertEqual(len(stored_opposites), 4)
        self.assertEqual(len(set(stored_opposites)), 4)
        self.assertEqual(set(stored_opposites), expected_opposites)

    def test_every_node_has_six_derived_geometric_neighbors(self):
        node_ids = {node["node_id"] for node in self.nodes["nodes"]}
        neighbors = {node_id: set() for node_id in node_ids}

        for a, b in self.topology["links"]:
            self.assertIn(a, neighbors)
            self.assertIn(b, neighbors)
            self.assertNotEqual(a, b)
            neighbors[a].add(b)
            neighbors[b].add(a)

        calculated_degree = {
            node_id: len(adjacent)
            for node_id, adjacent in neighbors.items()
        }

        self.assertEqual(len(node_ids), 8)
        self.assertEqual(calculated_degree, {
            node_id: 6 for node_id in node_ids
        })
        self.assertEqual(self.topology["degree_by_node"],
                         calculated_degree)
        self.assertEqual(
            {node_id: set(adjacent)
             for node_id, adjacent in self.topology["neighbors"].items()},
            neighbors,
        )


if __name__ == "__main__":
    unittest.main()
