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

"""A toy HaPPY-code-inspired model of emergent bulk geometry.

Six qubits sit on a boundary circle. Each ring edge has one RXX gate joining its
two qubits, and the slider for that edge sets the gate's angle. From the
resulting 6-qubit state we compute genuine von Neumann entanglement entropies
(via partial trace, not an approximation).

Two things are drawn from them. An edge's brightness is the mutual information
of its two qubits, I = S(i) + S(j) - S(i,j): how much that pair shares with each
other. A bulk point's radius follows its qubit's entropy, with a simplified
Ryu-Takayanagi-style rule: more entanglement pushes it outward, toward the
boundary, echoing the RT area law's own direction (more entropy, a larger
minimal surface).

This is an explicit toy model: a real quantum circuit and real entropies,
but a simplified geometric mapping, not an exact minimal-surface
computation or a rigorous HaPPY perfect-tensor code.

Raising one edge slightly dims its neighbors. That's real: a qubit has limited
entanglement to share (monogamy), and each one sits on two edges.
"""

import math

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, entropy, partial_trace

NUM_QUBITS = 6

THETA_MAX = math.pi / 4
"""RXX angle at full strength. Much beyond this, neighboring edges compete so
hard that raising every slider together makes the pairs share less, not more."""


def _binary_entropy(p: float) -> float:
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


S_MAX = _binary_entropy((1 + math.cos(THETA_MAX) ** 2) / 2)
"""Max single-qubit entropy, in bits: both of the qubit's edges at full strength (about 0.81).

Normalizes bulk radius, so the bulk reaches the boundary when every slider is at 1.
"""

MI_EDGE_MAX = 2 * _binary_entropy((1 + math.cos(THETA_MAX)) / 2)
"""Max mutual information of an edge, in bits: that edge at full strength, its neighbors at 0 (about 1.20)."""

R_MAX = 200.0
"""Boundary circle radius in px; also the max bulk node radius."""

R_MIN = 40.0
"""Min bulk node radius in px, so the bulk polygon never collapses to a point."""

ANGLE_OFFSET = -math.pi / 2
"""Rotate the layout so boundary qubit 0 sits at 12 o'clock."""


def _clean(value: float) -> float:
    """Normalize signed -0.0 (a real artifact of entropy()'s floating-point sum) to 0.0."""
    return 0.0 if value == 0 else float(value)


def build_circuit(strengths: list[float]) -> QuantumCircuit:
    """Build the 6-qubit boundary ring circuit for the given per-edge strengths in [0, 1]."""
    qc = QuantumCircuit(NUM_QUBITS)
    for i, strength in enumerate(strengths):
        qc.rxx(strength * THETA_MAX, i, (i + 1) % NUM_QUBITS)
    return qc


def compute_entanglement(qc: QuantumCircuit) -> tuple[list[float], list[float]]:
    """Return (S_i x6, I_edge_i x6): single-qubit entropies and each edge's mutual information."""
    state = Statevector.from_instruction(qc)

    single = []
    for i in range(NUM_QUBITS):
        trace_out = [q for q in range(NUM_QUBITS) if q != i]
        reduced = partial_trace(state, trace_out)
        single.append(_clean(entropy(reduced, base=2)))

    edges = []
    for i in range(NUM_QUBITS):
        j = (i + 1) % NUM_QUBITS
        trace_out = [q for q in range(NUM_QUBITS) if q not in (i, j)]
        reduced = partial_trace(state, trace_out)
        edges.append(max(0.0, single[i] + single[j] - float(entropy(reduced, base=2))))

    return single, edges


def layout_geometry(single_entropies: list[float], edge_information: list[float]) -> dict:
    """Turn per-qubit entropies and per-edge mutual information into boundary/bulk node and edge coordinates.

    Pure function (no Qiskit dependency) so both the quantum path and the
    classical random-graph baseline can share the exact same geometric mapping.
    """
    boundary_nodes = []
    bulk_nodes = []

    for i in range(NUM_QUBITS):
        angle = ANGLE_OFFSET + (2 * math.pi * i / NUM_QUBITS)
        bx = R_MAX * math.cos(angle)
        by = R_MAX * math.sin(angle)
        boundary_nodes.append(
            {"index": i, "angle": angle, "x": bx, "y": by, "entropy": single_entropies[i]}
        )

        radius = R_MAX * (single_entropies[i] / S_MAX)
        radius = max(R_MIN, min(R_MAX, radius))
        ix = radius * math.cos(angle)
        iy = radius * math.sin(angle)
        bulk_nodes.append({"index": i, "angle": angle, "x": ix, "y": iy, "radius": radius})

    boundary_edges = [
        {"index": i, "source": i, "target": (i + 1) % NUM_QUBITS, "mutual_information": edge_information[i]}
        for i in range(NUM_QUBITS)
    ]
    bulk_edges = [
        {"source": i, "target": (i + 1) % NUM_QUBITS} for i in range(NUM_QUBITS)
    ]

    return {
        "boundary_nodes": boundary_nodes,
        "boundary_edges": boundary_edges,
        "bulk_nodes": bulk_nodes,
        "bulk_edges": bulk_edges,
    }


def quantum_geometry(strengths: list[float]) -> dict:
    """Build the ring circuit, compute real entanglement entropies, and derive bulk geometry."""
    qc = build_circuit(strengths)
    single, edges = compute_entanglement(qc)
    return layout_geometry(single, edges)
