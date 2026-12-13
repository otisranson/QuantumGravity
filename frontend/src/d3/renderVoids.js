import * as d3 from "d3";

const WIDTH = 780;
const HEIGHT = 400;
const MARGIN = 40;
const UNIT = 42; // px per unit of distance; fixed, so stretching is visible
const TRANSITION_MS = 400;

const linkColor = d3
  .scalePow()
  .exponent(0.5)
  .domain([0, 0.1, 0.25, 0.4])
  .range(["#0d366b", "#256abf", "#6da7ec", "#cde2fb"])
  .interpolate(d3.interpolateRgb)
  .clamp(true);
const linkWidth = d3.scaleSqrt().domain([0, 0.4]).range([0.3, 5]).clamp(true);
const linkOpacity = d3.scaleSqrt().domain([0, 0.4]).range([0.05, 1]).clamp(true);

const outline = d3
  .line()
  .x((d) => d.px)
  .y((d) => d.py)
  .curve(d3.curveCatmullRomClosed);

/** Draw the two voids, the qubits, and the correlations between them. D3 owns the <svg> subtree. */
export function renderVoids(svgEl, data) {
  if (!svgEl || !data) return;
  const svg = d3.select(svgEl).attr("viewBox", `${-WIDTH / 2} ${-HEIGHT / 2} ${WIDTH} ${HEIGHT}`);

  let scene = svg.select("g.scene");
  if (scene.empty()) {
    scene = svg.append("g").attr("class", "scene");
    for (const layer of ["links", "voids", "nodes"]) scene.append("g").attr("class", layer);
  }

  const [x0, x1] = d3.extent(data.nodes, (n) => n.x);
  const [y0, y1] = d3.extent(data.nodes, (n) => n.y);
  // Zoom out only when the drawing would otherwise leave the frame.
  const unit = Math.min(
    UNIT,
    (WIDTH - 2 * MARGIN) / Math.max(x1 - x0, 1e-6),
    (HEIGHT - 2 * MARGIN) / Math.max(y1 - y0, 1e-6),
  );
  const nodes = data.nodes.map((n) => ({
    ...n,
    px: (n.x - (x0 + x1) / 2) * unit,
    py: -(n.y - (y0 + y1) / 2) * unit,
  }));

  const place = (sel) =>
    sel
      .attr("x1", (d) => nodes[d.source].px)
      .attr("y1", (d) => nodes[d.source].py)
      .attr("x2", (d) => nodes[d.target].px)
      .attr("y2", (d) => nodes[d.target].py)
      .attr("stroke", (d) => linkColor(d.mutual_information))
      .attr("stroke-width", (d) => linkWidth(d.mutual_information))
      .attr("stroke-opacity", (d) => linkOpacity(d.mutual_information));
  scene
    .select("g.links")
    .selectAll("line")
    .data(data.links, (d) => `${d.source}-${d.target}`)
    .join((enter) => place(enter.append("line").attr("stroke-linecap", "round")))
    .transition()
    .duration(TRANSITION_MS)
    .call(place);

  const voids = ["void_a", "void_b"].map((kind) => nodes.filter((n) => n.kind === kind));
  scene
    .select("g.voids")
    .selectAll("path")
    .data(voids)
    .join((enter) =>
      enter
        .append("path")
        .attr("fill", "#000000")
        .attr("stroke", "#d95926")
        .attr("stroke-width", 2)
        .attr("d", outline),
    )
    .transition()
    .duration(TRANSITION_MS)
    .attr("d", outline);

  const move = (sel) => sel.attr("transform", (d) => `translate(${d.px},${d.py})`);
  const groups = scene
    .select("g.nodes")
    .selectAll("g")
    .data(nodes, (d) => d.index)
    .join((enter) => {
      const g = move(enter.append("g"));
      g.append("circle")
        .attr("r", (d) => (d.kind === "space" ? 8 : 6))
        .attr("fill", (d) => (d.kind === "space" ? "#3987e5" : "#d95926"))
        .attr("stroke", "#ffffff")
        .attr("stroke-width", 1.5);
      g.append("title");
      return g;
    });
  groups
    .select("title")
    .text((d) => `${d.kind === "space" ? "Space" : "Horizon"} qubit: S = ${d.entropy.toFixed(3)} bits`);
  groups.transition().duration(TRANSITION_MS).call(move);
}
