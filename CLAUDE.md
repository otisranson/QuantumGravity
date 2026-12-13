# QuantumGravity

Toy models of space emerging from entanglement. FastAPI + Qiskit backend, React + D3 frontend.
See `README.md` for what each model does.

## Commands

```bash
./run.sh                                             # backend :8000 + Vite :5173, installs on first run
.venv/bin/ruff check .                               # Python lint (root venv, from requirements-dev.txt)
cd frontend && npm run lint && npm run build         # what CI runs for the frontend
cd backend && .venv/bin/python horizon_entropy.py    # void entropy vs ring size and crossing links
cd backend && .venv/bin/python self_wiring.py        # self-wiring experiment, a minute or so
```

There are two virtualenvs: `.venv` (ruff only) and `backend/.venv` (the app and experiments).
There is no test suite; check changes by running the app and the experiment scripts.

## Models

- **Space inside a ring** (`backend/app/happy_code.py`): 6 qubits. Uses von Neumann entropies, not
  mutual information. Angles are fixed by hand; entropy sets only the radius.
- **Space between voids** (`backend/app/voids.py`, the default view): two 4-qubit rings with nothing
  inside, 6 space qubits between. Distance is `-ln(I / 2)` over shortest paths, where `I` is mutual
  information, flattened to 2D.
- **Self-wiring** (`backend/self_wiring.py`): script only, not in the app. Random starting links
  reshape themselves.

## Things to know

- `frontend/src/constants.js` mirrors constants in `happy_code.py`; change both together.
- The `RY`+`CX` circuit in `happy_code.py` doesn't suit the void model: weakening the bridge barely
  changes anything. `voids.py` uses ramped `RXX` + `RZ` layers so correlations fade with distance.
- `MI_FLOOR` in `voids.py` is a chosen cutoff, set just above chance correlations in a random
  14-qubit state. It decides where space "tears".
- `self_wiring.quantum()` is a faster version of the `voids.build_state` circuit. Keep the gate
  angles and `LAYERS` the same in both.

## Findings so far

- A void's entropy tracks the links crossing its edge (about 0.27 bits each), not its ring size.
  This is common in locally entangled states, so it is not evidence of gravity.
- Self-wiring by mutual information alone gives a uniform blob or isolated pairs, never space.
- Adding the pruning rule gives connected, low-dimensional networks, but classical stand-ins pass
  the same test. Line-like runs, quantum vs best classical: 28 vs 12 of 40 at 10 qubits, 34 vs 31 at
  8, and a 12-qubit run was inconclusive. A hint at most.

## Working on the physics

- Say what is assumed (wiring, distance rule, empty voids) and what follows from it. Never present
  these toys as evidence about real black holes or spacetime.
- Every "space emerged" claim needs a control: a scrambled state, shuffled correlations, or a
  classical stand-in. Set the test before looking, and confirm on fresh seeds.

## Next ideas

1. Energy version of self-wiring: let qubits settle into their lowest-energy state with links
   costing something, and see if locality appears without the pruning rule.
2. A third void: does it change the space between the other two?
