import { useEffect, useRef } from "react";
import { renderVoids } from "../d3/renderVoids.js";

export default function VoidCanvas({ data }) {
  const svgRef = useRef(null);

  useEffect(() => {
    renderVoids(svgRef.current, data);
  }, [data]);

  return (
    <div className="void-canvas">
      <svg ref={svgRef} role="img" aria-label="Two voids and the space between them" />
    </div>
  );
}
