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
"""Can space wire itself? Qubits start with random links and no layout.

Each step: run the circuit, measure the mutual information of every pair, and
make that the new link strengths, with a fixed budget per qubit. Optionally
prune: drop a link if some third qubit shares more with both ends than they
share with each other.

Finding: without pruning, no space forms (a uniform blob, or isolated pairs).
With pruning, connected low-dimensional networks form, but they also form when
the quantum state is swapped for classical stand-ins, so pruning does most of
the work. The quantum version is more line-like at 10 qubits, not at 8.

Run from backend/ (takes a minute or so):  .venv/bin/python self_wiring.py
"""

from collections import Counter

import numpy as np
from scipy.linalg import expm
from scipy.sparse.csgraph import connected_components, shortest_path

from app.voids import LAYERS, MI_MAX, mutual_information

BUDGET = 3.0  # total link strength per qubit
EXPONENT = 0.5  # link strength grows as information ** EXPONENT
RATE = 0.3  # how far links move toward their new value each step
LINKED = 0.1  # links stronger than this count when naming the final shape
MAX_STEPS = 150


def hadamard_all(psi: np.ndarray, n: int) -> np.ndarray:
    t = psi.reshape([2] * n)
    for axis in range(n):
        a, b = np.take(t, 0, axis), np.take(t, 1, axis)
        t = np.stack([a + b, a - b], axis) / np.sqrt(2)
    return t.reshape(-1)


def quantum(weights: np.ndarray) -> np.ndarray:
    """Mutual information after the app.voids circuit, with any link strengths.

    Same gates, but all links in a layer commute, so each layer is applied at once.
    """
    n = len(weights)
    z = 1 - 2 * ((np.arange(2**n)[:, None] >> np.arange(n)) & 1)
    pair = 0.5 * ((z @ weights) * z).sum(1)
    total = z.sum(1)
    psi = np.zeros(2**n, complex)
    psi[0] = 1
    for layer in range(1, LAYERS + 1):
        ramp = layer / LAYERS
        psi = hadamard_all(np.exp(0.175j * ramp * pair) * hadamard_all(psi, n), n)
        psi = psi * np.exp(0.5j * (1 - 0.5 * ramp) * total)
    return mutual_information(psi)


def spreading(weights: np.ndarray) -> np.ndarray:
    """Classical stand-in: closeness summed over every route through the links."""
    m = expm(weights)
    scale = np.sqrt(np.diag(m))
    m = m / scale[:, None] / scale[None]
    np.fill_diagonal(m, 0)
    return m


def unchanged(weights: np.ndarray) -> np.ndarray:
    """Classical stand-in: closeness is just the link itself."""
    return weights.copy()


def share_budget(m: np.ndarray) -> np.ndarray:
    m = m.copy()
    for _ in range(60):
        r = np.sqrt(BUDGET / np.maximum(m.sum(1), 1e-300))
        m = m * r[:, None] * r[None]
    return np.minimum(m, 1)


def prune(m: np.ndarray) -> np.ndarray:
    other = 1 - np.eye(len(m))
    via = (np.minimum(m[:, None, :], m[None, :, :]) * other[:, None, :] * other[None, :, :]).max(axis=2)
    return np.where(m >= via, m, 0)


def evolve(closeness, n: int, seed: int, pruning: bool) -> np.ndarray:
    start = np.triu(np.random.default_rng(seed).random((n, n)), 1)
    weights = share_budget(start + start.T)
    for _ in range(MAX_STEPS):
        m = closeness(weights)
        if pruning:
            m = prune(m)
        new = share_budget(m**EXPONENT + 1e-12 * (1 - np.eye(n)))
        done = abs(new - weights).max() < 1e-3
        weights = (1 - RATE) * weights + RATE * new
        if done:
            break
    return weights


def shape(weights: np.ndarray) -> str:
    links = weights > LINKED
    n, count, most = len(weights), links.sum() // 2, links.sum(1).max()
    if connected_components(links)[0] > 1:
        return "pieces"
    if most == 2:
        return "ring" if count == n else "line"
    if most == 3 and count <= n + 1:
        return "near-line"
    return "blob" if count == n * (n - 1) // 2 else "other"


def flatness(m: np.ndarray) -> float:
    """How much of the network's distance structure fits in 2D (1 = all of it)."""
    steps = np.maximum(-np.log(np.maximum(m, 1e-9) / MI_MAX), 1e-9)
    np.fill_diagonal(steps, 0)
    center = np.eye(len(m)) - 1 / len(m)
    vals = np.linalg.eigvalsh(-0.5 * center @ shortest_path(steps) ** 2 @ center)
    return float(vals[-2:].sum() / abs(vals).sum())


def is_spacelike(weights: np.ndarray, seed: int) -> bool:
    """Connected, and flatter than the same correlations dealt out to random pairs."""
    if connected_components(weights > LINKED)[0] > 1:
        return False
    m, rng, iu = quantum(weights), np.random.default_rng(seed), np.triu_indices(len(weights), 1)
    shuffled = []
    for _ in range(20):
        s = np.zeros_like(m)
        s[iu] = rng.permutation(m[iu])
        shuffled.append(flatness(s + s.T))
    return flatness(m) > np.mean(shuffled) + 0.1


if __name__ == "__main__":
    seeds = range(100, 140)
    cases = [
        ("quantum, no pruning", quantum, False),
        ("quantum, pruning", quantum, True),
        ("classical spreading, pruning", spreading, True),
        ("links only, pruning", unchanged, True),
    ]
    for n in (8, 10):
        print(f"{n} qubits, {len(seeds)} random starts")
        for name, closeness, pruning in cases:
            final = {s: evolve(closeness, n, s, pruning) for s in seeds}
            shapes = Counter(shape(w) for w in final.values())
            line_like = shapes["line"] + shapes["ring"] + shapes["near-line"]
            passed = sum(is_spacelike(w, s) for s, w in final.items())
            print(f"  {name:30} space-like {passed:2}  line-like {line_like:2}  {dict(shapes)}")
