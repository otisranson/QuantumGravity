# QuantumGravity

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![Node.js 20.19+](https://img.shields.io/badge/node-20.19%2B-339933)
[![Built with Qiskit](https://img.shields.io/badge/built%20with-Qiskit-6929C4)](https://www.ibm.com/quantum/qiskit)

A full-stack toy demo of emergent bulk geometry from boundary entanglement, loosely inspired by
the HaPPY code (a holographic quantum error-correcting code from the AdS/CFT correspondence).

> Split out of [otisranson/QuantumResearch](https://github.com/otisranson/QuantumResearch) with
> full git history.

## What it does

Six "boundary" qubits sit in a ring. A [Qiskit](https://www.ibm.com/quantum/qiskit) circuit
entangles adjacent pairs by a tunable amount, and real von Neumann entanglement entropies
(computed via partial trace, not approximated) are used to derive a deformable interior "bulk"
geometry. More entanglement pushes the bulk outward toward the boundary, echoing the direction
the Ryu-Takayanagi formula relates entropy to minimal-surface area; weak entanglement leaves it
collapsed toward the center.

Sliders tune the entanglement strength of each ring edge, and a toggle compares the
quantum-derived geometry against a classical baseline: the same layout math, driven by seeded
random numbers instead of a circuit.

This is an explicit toy model: a real (simulated) quantum circuit and real entropies, but a
simplified geometric mapping, not an exact minimal-surface computation or a rigorous HaPPY
perfect-tensor code.

Because neighboring edges share qubits and the `CX` gates close the ring, moving a single slider
can change the entropies all the way around. That's a property of the circuit, not a bug.

### Space between voids

A second view inverts the model. Two rings of four qubits are horizons with nothing inside, and
six more qubits form the space between them. Distance isn't placed by hand: it is read off the
mutual information between qubits, so strongly correlated means close. Weakening the bridge in the
middle stretches space until the two sides disconnect. A scrambled (random) state is the control:
much more entangled, but with no geometry at all.

The voids being empty, the wiring, and the distance rule are assumptions. That the space tears when
the bridge is cut follows directly from them. A less direct result: a void's entropy tracks the
number of links crossing its edge, not the number of qubits in its ring
(`cd backend && .venv/bin/python horizon_entropy.py`). That resembles black hole entropy scaling
with area, but it is common to locally entangled quantum states, not evidence of gravity.

### Can space wire itself?

`backend/self_wiring.py` drops the hand-drawn wiring: links start random and are strengthened by the
mutual information they produce, within a fixed budget per qubit. On its own that gives no space,
only a uniform blob or isolated pairs. Adding a pruning rule (drop a link when a third qubit explains
it better) gives connected, low-dimensional networks, but classical stand-ins for the quantum state
do the same, so the pruning is doing most of the work. The quantum version is more line-like at 10
qubits (28 of 40 runs, against 12 of 40 for the best classical one) but not at 8.

## Run it

Needs **Python 3.12+** and **Node.js 20.19+** (or 22.13+, or 24+) with npm.

```bash
./run.sh
```

Then open the URL Vite prints (typically http://localhost:5173). This single command creates a
Python virtualenv, installs backend and frontend dependencies if needed, and starts both the
FastAPI backend (port 8000) and the Vite dev server.

## Layout

- `backend/app/happy_code.py`: the circuit, the entropies, and the entropy-to-geometry mapping
- `backend/app/baseline.py`: the classical random baseline
- `backend/app/voids.py`: the two-void model
- `backend/app/main.py`: the API, `POST /api/geometry` (six strengths in `[0, 1]`),
  `GET /api/baseline?seed=42`, and `POST /api/voids`
- `frontend/`: the React + D3 app

## Linting

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements-dev.txt
./.venv/bin/ruff check .

cd frontend && npm ci && npm run lint
```

`.github/workflows/lint.yml` runs both, plus a frontend build, on every push and pull request.

## License

[Apache 2.0](LICENSE)
