const VEGA_CONFIG = {
  mark: { color: "#2F5D5B" },
  range: { category: ["#2F5D5B", "#B9C7C3"] },
  axis: {
    labelFont: "system-ui, sans-serif",
    titleFont: "system-ui, sans-serif",
    labelFontSize: 12,
    titleFontSize: 12,
    labelColor: "#3f3a33",
    titleColor: "#3f3a33",
    gridColor: "#e6e0d4",
  },
  legend: {
    labelFont: "system-ui, sans-serif",
    titleFont: "system-ui, sans-serif",
    orient: "bottom",
  },
  view: { stroke: null },
  bar: { cornerRadiusTopLeft: 2, cornerRadiusTopRight: 2 },
};

function mountGallery() {
  const node = document.getElementById("gallery-specs");
  if (!node || typeof vegaEmbed !== "function") return;
  let specs = {};
  try {
    specs = JSON.parse(node.textContent || "{}");
  } catch (err) {
    return;
  }
  document.querySelectorAll(".vega-host").forEach((host) => {
    const source = specs[host.dataset.specId];
    if (!source) return;
    const spec = Object.assign({}, source);
    delete spec.title;
    const frame = host.parentElement;
    const max = frame ? frame.clientWidth - 16 : 0;
    if (spec.width && max > 80 && spec.width > max) {
      const scale = max / spec.width;
      spec.width = Math.floor(spec.width * scale);
      if (spec.height) spec.height = Math.floor(spec.height * scale);
    }
    vegaEmbed(host, spec, { actions: false, renderer: "svg", config: VEGA_CONFIG }).catch(() => {
      host.insertAdjacentHTML("beforeend", "<p class=\"chart-fallback\">The chart could not be drawn.</p>");
    });
  });
}

mountGallery();
