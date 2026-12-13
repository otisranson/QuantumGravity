# Copyright 2026 Otis Ranson
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""The inverse of happy_code.py: space grows outside the rings, not inside.

Two rings of four qubits are horizons around nothing. Six more qubits are the
space between them. No qubit lives inside a ring; that the inside is empty is
an assumption of the model, not a result (for a pure state a ring and its
complement have equal entropy, so entropy can't say which side is the void).

Positions aren't placed by hand. The circuit is run, the mutual information of
every pair of qubits is computed, and distance is read off it: strongly
correlated means close. The distances are then flattened into 2D.

What is put in: which qubits get linked (LINKS), and the distance rule. What
comes out: how far apart everything ends up, and whether the two sides are
connected at all. This is a toy, not a solution of any gravity theory.
"""

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from scipy.sparse.csgraph import shortest_path

VOID_A = [0, 1, 2, 3]  # top, right, bottom, left
VOID_B = [4, 5, 6, 7]
SPACE = [8, 9, 10, 11, 12, 13]  # near A: top, middle, bottom; then near B
LEFT = VOID_A + SPACE[:3]
NUM_SITES = 14

BRIDGE_LINKS = [(8, 11), (9, 12), (10, 13)]
"""The only links joining A's side to B's side."""

LOCAL_LINKS = [
    (0, 1), (1, 2), (2, 3), (3, 0),
    (4, 5), (5, 6), (6, 7), (7, 4),
    (0, 8), (1, 9), (2, 10), (8, 9), (9, 10),
    (4, 11), (7, 12), (6, 13), (11, 12), (12, 13),
]  # fmt: skip
LINKS = LOCAL_LINKS + BRIDGE_LINKS

LAYERS = 10
"""Circuit depth. Links ramp up over the layers, so correlations fade with distance."""

MI_MAX = 2.0
"""Most mutual information two qubits can share, in bits."""

MI_FLOOR = 2e-3
"""Pairs sharing less than this many bits count as unconnected.

A chosen cutoff, set just above what pairs in a random 14-qubit state share by
chance. It decides exactly where space "tears" as the bridge weakens.
"""

TEAR_GAP = 8.0
"""Drawn gap between disconnected pieces. Their true distance is undefined, so this is only for display."""

# Wiring diagram, used only to rotate/flip the finished embedding into a steady orientation.
REFERENCE = np.array(
    [(-3, 1), (-2, 0), (-3, -1), (-4, 0), (3, 1), (4, 0), (3, -1), (2, 0),
     (-1, 1), (-1, 0), (-1, -1), (1, 1), (1, 0), (1, -1)],
    dtype=float,
)  # fmt: skip


def build_state(strength: float, bridge: float, links=None, num_qubits: int = NUM_SITES) -> np.ndarray:
    """Run the circuit. `strength` scales every link; `bridge` further scales the bridge links."""
    links = LINKS if links is None else links
    qc = QuantumCircuit(num_qubits)
    for layer in range(1, LAYERS + 1):
        ramp = layer / LAYERS
        for a, b in links:
            weight = strength * (bridge if (a, b) in BRIDGE_LINKS and links is LINKS else 1.0)
            qc.rxx(-0.35 * ramp * weight, a, b)
        for q in range(num_qubits):
            qc.rz(-(1 - 0.5 * ramp), q)
    return Statevector(qc).data


def scrambled_state(seed: int) -> np.ndarray:
    """A random state: far more entangled than the circuit's, but with no notion of who is near whom."""
    rng = np.random.default_rng(seed)
    psi = rng.normal(size=2**NUM_SITES) + 1j * rng.normal(size=2**NUM_SITES)
    return psi / np.linalg.norm(psi)


def region_entropy(psi: np.ndarray, region: list[int]) -> float:
    """Von Neumann entropy, in bits, of a set of qubits."""
    n = int(np.log2(psi.size))
    axes = [n - 1 - q for q in region]  # Qiskit puts qubit 0 in the last axis
    block = np.moveaxis(psi.reshape([2] * n), axes, range(len(axes))).reshape(2 ** len(region), -1)
    p = np.linalg.svd(block, compute_uv=False) ** 2
    p = p[p > 1e-14]
    return max(0.0, float(-(p * np.log2(p)).sum()))


def mutual_information(psi: np.ndarray) -> np.ndarray:
    n = int(np.log2(psi.size))
    single = [region_entropy(psi, [i]) for i in range(n)]
    mi = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            mi[i, j] = mi[j, i] = max(0.0, single[i] + single[j] - region_entropy(psi, [i, j]))
    return mi


def distances(mi: np.ndarray) -> np.ndarray:
    """Shortest-path distance with step length -ln(I / I_max); inf where nothing connects."""
    steps = np.where(mi > MI_FLOOR, -np.log(np.maximum(mi, MI_FLOOR) / MI_MAX), np.inf)
    # csgraph drops zero-weight edges, so keep maximally entangled pairs a hair apart.
    steps = np.maximum(steps, 1e-9)
    np.fill_diagonal(steps, 0)
    return shortest_path(steps, directed=False)


def flatten(d: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Place connected points in 2D so their gaps match d as well as possible (MDS, refined by SMACOF)."""
    n = len(d)
    if n == 1:
        return np.zeros((1, 2))
    center = np.eye(n) - 1 / n
    vals, vecs = np.linalg.eigh(-0.5 * center @ d**2 @ center)
    pos = vecs[:, -2:] * np.sqrt(np.maximum(vals[-2:], 0))
    for _ in range(200):
        gap = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
        b = -d / np.maximum(gap, 1e-9)
        np.fill_diagonal(b, 0)
        np.fill_diagonal(b, -b.sum(1))
        pos = b @ pos / n

    # Rotate/flip only: distances are untouched.
    u, _, vt = np.linalg.svd(pos.T @ (reference - reference.mean(0)))
    return pos @ u @ vt


def embed(dist: np.ndarray) -> tuple[np.ndarray, float]:
    """Flatten distances to 2D. Returns positions and stress (0 = flat fits perfectly).

    Disconnected pieces are flattened separately and set apart for display.
    """
    finite = np.isfinite(dist)
    pieces = [np.flatnonzero(row) for row in np.unique(finite, axis=0)]
    pos = np.zeros((len(dist), 2))
    for piece in pieces:
        pos[piece] = flatten(dist[np.ix_(piece, piece)], REFERENCE[piece])

    gap = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
    stress = np.sqrt(((gap - dist)[finite] ** 2).sum() / max((dist[finite] ** 2).sum(), 1e-12))

    if len(pieces) > 1:
        wanted = TEAR_GAP if len(pieces) == 2 else TEAR_GAP / 4
        for spread in np.arange(0, 30, 0.25):
            placed = pos.copy()
            for piece in pieces:
                placed[piece] += spread * REFERENCE[piece].mean(0)
            between = np.linalg.norm(placed[:, None] - placed[None], axis=-1)[~finite]
            if between.min() >= wanted:
                break
        pos = placed
    return pos, float(stress)


def void_geometry(strength: float, bridge: float, scrambled: bool = False, seed: int = 42) -> dict:
    psi = scrambled_state(seed) if scrambled else build_state(strength, bridge)
    mi = mutual_information(psi)
    dist = distances(mi)
    pos, stress = embed(dist)

    between = float(dist[np.ix_(VOID_A, VOID_B)].min())
    s_a, s_b = region_entropy(psi, VOID_A), region_entropy(psi, VOID_B)
    nodes = [
        {
            "index": i,
            "kind": "void_a" if i in VOID_A else "void_b" if i in VOID_B else "space",
            "x": float(pos[i, 0]),
            "y": float(pos[i, 1]),
            "entropy": region_entropy(psi, [i]),
        }
        for i in range(NUM_SITES)
    ]
    links = [
        {"source": i, "target": j, "mutual_information": float(mi[i, j])}
        for i in range(NUM_SITES)
        for j in range(i + 1, NUM_SITES)
        if mi[i, j] > MI_FLOOR
    ]
    return {
        "nodes": nodes,
        "links": links,
        "void_distance": between if np.isfinite(between) else None,
        "void_entropy_a": s_a,
        "void_entropy_b": s_b,
        "void_mutual_information": max(0.0, s_a + s_b - region_entropy(psi, SPACE)),
        "bridge_entropy": region_entropy(psi, LEFT),
        "stress": stress,
    }
