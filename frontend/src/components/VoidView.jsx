import { useCallback, useEffect, useRef, useState } from "react";
import { fetchVoids } from "../api.js";
import { useDebouncedCallback } from "../useDebouncedCallback.js";
import VoidCanvas from "./VoidCanvas.jsx";

const bits = (value) => `${value.toFixed(2)} bits`;

function Slider({ label, value, onChange, disabled }) {
  return (
    <label className="slider-row">
      <span>{label}</span>
      <input
        type="range"
        min="0"
        max="1"
        step="0.01"
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      <span className="slider-value">{value.toFixed(2)}</span>
    </label>
  );
}

export default function VoidView() {
  const [params, setParams] = useState({ strength: 1, bridge: 1, scrambled: false });
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const requestId = useRef(0);

  const load = useCallback(async (current) => {
    const id = ++requestId.current;
    try {
      const result = await fetchVoids(current);
      if (id === requestId.current) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (id === requestId.current) setError(err.message);
    }
  }, []);
  const debouncedLoad = useDebouncedCallback(load, 80);

  useEffect(() => {
    debouncedLoad(params);
  }, [params, debouncedLoad]);

  const set = (patch) => setParams((current) => ({ ...current, ...patch }));
  const torn = data && data.void_distance === null;

  return (
    <main className="app-main">
      <div className="hero-panel">
        <VoidCanvas data={data} />
        {error && <p className="error-banner">{error}</p>}
        {data && (
          <dl className="readouts">
            <div>
              <dt>Distance between voids</dt>
              <dd>{torn ? "no connection" : data.void_distance.toFixed(2)}</dd>
            </div>
            <div>
              <dt>Entropy of each void</dt>
              <dd>{bits(data.void_entropy_a)}</dd>
            </div>
            <div>
              <dt>Shared between voids</dt>
              <dd>{data.void_mutual_information.toFixed(4)} bits</dd>
            </div>
            <div>
              <dt>Entropy across the bridge</dt>
              <dd>{bits(data.bridge_entropy)}</dd>
            </div>
          </dl>
        )}
        {torn && <p className="sliders-hint">Disconnected pieces have no real distance, so where they sit relative to each other is arbitrary.</p>}
      </div>

      <aside className="side-panel">
        <div className="sliders">
          <h2>Entanglement</h2>
          <p className="sliders-hint">Weaken the bridge and watch space stretch, then tear.</p>
          <Slider
            label="Bridge"
            value={params.bridge}
            disabled={params.scrambled}
            onChange={(bridge) => set({ bridge })}
          />
          <Slider
            label="All links"
            value={params.strength}
            disabled={params.scrambled}
            onChange={(strength) => set({ strength })}
          />
          <label className="check-row">
            <input
              type="checkbox"
              checked={params.scrambled}
              onChange={(event) => set({ scrambled: event.target.checked })}
            />
            <span>Scramble: use a random state instead</span>
          </label>
        </div>

        <div className="legend">
          <h2>Legend</h2>
          <ul>
            <li>
              <span className="legend-swatch legend-void" aria-hidden="true" />
              <div>
                <strong>Void</strong>
                <span>No qubits, no space. Its edge is four horizon qubits.</span>
              </div>
            </li>
            <li>
              <span className="legend-swatch legend-dot" aria-hidden="true" />
              <div>
                <strong>Space</strong>
                <span>Six qubits outside the voids.</span>
              </div>
            </li>
            <li>
              <span className="legend-swatch legend-line" aria-hidden="true" />
              <div>
                <strong>Mutual information</strong>
                <span>Brighter lines join qubits that are more correlated, and so closer.</span>
              </div>
            </li>
          </ul>
        </div>

        <div className="explanation-panel">
          <h2>What am I looking at?</h2>
          <p>
            Nothing here is placed by hand. A 14-qubit circuit is simulated, and each distance comes
            from how much information two qubits share. The picture is those distances flattened
            into 2D, so it is slightly distorted.
          </p>
          <p>
            Put in by us: which qubits get linked, the distance rule, and that the voids are empty.
            The model shows what follows from that; it does not prove black holes are empty.
          </p>
          <p>
            Scrambling is the control. A random state is far more entangled, yet no pair is close to
            any other: entanglement alone is not enough to make space, it has to be arranged locally.
          </p>
        </div>
      </aside>
    </main>
  );
}
