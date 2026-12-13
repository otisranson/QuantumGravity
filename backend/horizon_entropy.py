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
"""Does a void's entropy follow its ring size, or the links crossing its edge?

Run from backend/:  .venv/bin/python horizon_entropy.py
"""

from app.voids import build_state, region_entropy


def ring_entropy(ring: int, crossing: int) -> float:
    """One ring of `ring` qubits inside another, joined by `crossing` links."""
    inner = [(i, (i + 1) % ring) for i in range(ring)]
    outer = [(ring + a, ring + b) for a, b in inner]
    across = [(i, ring + i) for i in range(crossing)]
    return region_entropy(build_state(1, 1, inner + outer + across, 2 * ring), list(range(ring)))


if __name__ == "__main__":
    print("6-qubit ring, varying crossing links:")
    for k in range(7):
        print(f"  {k} links: {ring_entropy(6, k):.3f} bits")
    print("3 crossing links, varying ring size:")
    for n in range(3, 8):
        print(f"  {n} qubits: {ring_entropy(n, 3):.3f} bits")
