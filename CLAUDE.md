# QuantumGravity

A toy model of space emerging from entanglement: six qubits in a ring, with a "bulk" geometry inside
shaped by their entropies. FastAPI + Qiskit backend, React + D3 frontend. See `README.md`.

## Commands

```bash
./run.sh                                       # backend :8000 + Vite :5173, installs on first run
.venv/bin/ruff check .                         # Python lint (root venv, from requirements-dev.txt)
cd frontend && npm run lint && npm run build   # what CI runs for the frontend
```

There are two virtualenvs: `.venv` (ruff only) and `backend/.venv` (the app). There is no test suite;
check changes by running the app.

## Things to know

- The model (`backend/app/happy_code.py`): one RXX gate per edge, angle set by its slider. Node angles
  are fixed by hand; a qubit's entropy sets its bulk radius; an edge's brightness is the mutual
  information of its pair.
- Don't show a pair's joint entropy as edge brightness. That measures the pair's entanglement with the
  other four qubits, and it moved against the sliders. After changing the circuit, check that raising
  a slider always brightens its own edge.
- `frontend/src/constants.js` mirrors constants in `happy_code.py`; change both together.
- This is a toy. Say what is assumed, and don't present it as evidence about real spacetime.
- Black hole and self-wiring experiments were tried and deliberately removed. Don't bring them back
  unless asked; they are in the git history.
