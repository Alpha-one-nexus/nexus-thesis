"""
Nexus Digital Tesseract
Geometry Engine — Design 0.1

A mathematically defined four-dimensional hypercube (tesseract).
All geometry is represented in four Euclidean coordinates.
"""

from itertools import combinations, product
import math
import numpy as np


DIMENSIONS = 4


def generate_vertices():
    """Return the 16 vertices of a unit tesseract in four dimensions."""
    return np.array(list(product((-1.0, 1.0), repeat=DIMENSIONS)))


def generate_edges(vertices=None):
    """Return the 32 edges as pairs of vertex indices."""
    if vertices is None:
        vertices = generate_vertices()

    index = {tuple(v): i for i, v in enumerate(vertices)}
    edges = []

    for axis in range(DIMENSIONS):
        for signs in product((-1.0, 1.0), repeat=DIMENSIONS - 1):
            point = []
            sign_iter = iter(signs)

            for coordinate in range(DIMENSIONS):
                point.append(0.0 if coordinate == axis else next(sign_iter))

            first = point.copy()
            second = point.copy()
            first[axis] = -1.0
            second[axis] = 1.0

            edges.append((index[tuple(first)], index[tuple(second)]))

    return edges


def generate_square_faces(vertices=None):
    """Return the 24 square two-dimensional faces."""
    if vertices is None:
        vertices = generate_vertices()

    index = {tuple(v): i for i, v in enumerate(vertices)}
    faces = []

    for varying_axes in combinations(range(DIMENSIONS), 2):
        fixed_axes = [a for a in range(DIMENSIONS) if a not in varying_axes]

        for fixed_signs in product((-1.0, 1.0), repeat=2):
            face = []

            for varying_signs in product((-1.0, 1.0), repeat=2):
                point = [0.0] * DIMENSIONS

                for axis, sign in zip(varying_axes, varying_signs):
                    point[axis] = sign

                for axis, sign in zip(fixed_axes, fixed_signs):
                    point[axis] = sign

                face.append(index[tuple(point)])

            faces.append(tuple(face))

    return faces


def generate_cubic_cells(vertices=None):
    """Return the 8 three-dimensional cubic boundary cells."""
    if vertices is None:
        vertices = generate_vertices()

    index = {tuple(v): i for i, v in enumerate(vertices)}
    cells = []

    for fixed_axis in range(DIMENSIONS):
        varying_axes = [a for a in range(DIMENSIONS) if a != fixed_axis]

        for fixed_sign in (-1.0, 1.0):
            cell = []

            for signs in product((-1.0, 1.0), repeat=3):
                point = [0.0] * DIMENSIONS
                point[fixed_axis] = fixed_sign

                for axis, sign in zip(varying_axes, signs):
                    point[axis] = sign

                cell.append(index[tuple(point)])

            cells.append(tuple(cell))

    return cells


def rotation_matrix_4d(axis_a, axis_b, angle):
    """
    Construct a 4D rotation in the plane defined by two coordinate axes.

    axis_a and axis_b must be distinct integers from 0 through 3.
    The angle is measured in radians.
    """
    if axis_a not in range(4) or axis_b not in range(4):
        raise ValueError("Rotation axes must be between 0 and 3.")

    if axis_a == axis_b:
        raise ValueError("Rotation axes must be distinct.")

    c = math.cos(angle)
    s = math.sin(angle)

    matrix = np.identity(4)
    matrix[axis_a, axis_a] = c
    matrix[axis_b, axis_b] = c
    matrix[axis_a, axis_b] = -s
    matrix[axis_b, axis_a] = s

    return matrix


def rotate_vertices(vertices, matrix):
    """Apply a 4D rotation matrix to an array of vertices."""
    vertices = np.asarray(vertices, dtype=float)
    matrix = np.asarray(matrix, dtype=float)

    if vertices.ndim != 2 or vertices.shape[1] != 4:
        raise ValueError("Vertices must have shape (n, 4).")

    if matrix.shape != (4, 4):
        raise ValueError("Rotation matrix must have shape (4, 4).")

    return vertices @ matrix.T


def project_4d_to_3d(points, distance=3.0):
    """
    Perspective projection from four coordinates to three.

    Projection is along the fourth coordinate (w).
    This is a mathematical visualization, not evidence of a
    physically accessible fourth spatial dimension.
    """
    points = np.asarray(points, dtype=float)

    if points.ndim != 2 or points.shape[1] != 4:
        raise ValueError("Points must have shape (n, 4).")

    if not np.all(np.isfinite(points)):
        raise ValueError("Points must contain only finite values.")

    if not math.isfinite(distance) or distance <= np.max(points[:, 3]):
        raise ValueError("Projection distance must exceed every w coordinate.")

    scale = distance / (distance - points[:, 3])
    return points[:, :3] * scale[:, np.newaxis]


def tesseract_structure():
    """Generate the complete combinatorial structure."""
    vertices = generate_vertices()

    return {
        "vertices": vertices,
        "edges": generate_edges(vertices),
        "square_faces": generate_square_faces(vertices),
        "cubic_cells": generate_cubic_cells(vertices),
    }
