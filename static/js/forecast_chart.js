// Forecast chart: period means, LSTM forecast and persistence baseline at t + h,
// with the regulatory limit (high-risk colour) and medium-risk cutoff (amber).
(function () {
  const el = document.getElementById("chart-data");
  const canvas = document.getElementById("forecast-chart");
  if (!el || !canvas) return;
  const d = JSON.parse(el.textContent);
  const NAVY = "#1B2A6B", HIGH = "#C21F28", MED = "#9A5800", SLATE = "#5A6478";

  const labels = d.labels.slice();
  const n = labels.length;
  const fc = d.forecast;
  if (fc && !labels.includes(fc.label)) labels.push(fc.label);
  const flat = (v) => labels.map(() => v);
  const tail = (v) => labels.map((_, i) => (i === n - 1 ? d.values[n - 1] : i === labels.length - 1 ? v : null));

  const ds = [{
    label: `Observed (period mean, ${d.unit})`, data: d.values, borderColor: NAVY, backgroundColor: NAVY,
    pointRadius: 3, borderWidth: 2, spanGaps: true, tension: 0.2,
  }];
  if (fc && fc.lstm !== null) ds.push({
    label: "LSTM forecast at t + h", data: tail(fc.lstm), borderColor: NAVY, backgroundColor: "#fff",
    borderDash: [6, 4], pointRadius: 6, pointBorderWidth: 2, pointStyle: "rectRot", spanGaps: true,
  });
  if (fc) ds.push({
    label: "Persistence baseline", data: tail(fc.persistence), borderColor: SLATE, backgroundColor: SLATE,
    borderDash: [2, 3], pointRadius: 4, pointStyle: "triangle", spanGaps: true,
  });
  const line = (label, v, color, dash) => v === null ? null : {
    label, data: flat(v), borderColor: color, borderWidth: dash ? 1.5 : 2, borderDash: dash || [], pointRadius: 0,
  };
  [line("Upper limit", d.upper, HIGH), line("Lower limit", d.lower, HIGH),
   line("Medium-risk cutoff", d.warn_upper, MED, [5, 4]), line("Medium-risk cutoff (lower)", d.warn_lower, MED, [5, 4])]
    .filter(Boolean).forEach((x) => ds.push(x));

  // Shade the medium-risk band and the outside-the-limit zone behind the lines.
  const zones = {
    id: "riskZones",
    beforeDatasetsDraw(chart) {
      const { ctx, chartArea: a, scales: { y } } = chart;
      const band = (from, to, color) => {
        if (from === null || to === null) return;
        const top = Math.max(a.top, Math.min(y.getPixelForValue(from), y.getPixelForValue(to)));
        const bottom = Math.min(a.bottom, Math.max(y.getPixelForValue(from), y.getPixelForValue(to)));
        if (bottom > top) { ctx.fillStyle = color; ctx.fillRect(a.left, top, a.right - a.left, bottom - top); }
      };
      ctx.save();
      if (d.upper !== null) band(d.upper, y.max, "rgba(194,31,40,.07)");
      if (d.lower !== null) band(y.min, d.lower, "rgba(194,31,40,.07)");
      if (d.warn_upper !== null) band(d.warn_upper, d.upper ?? y.max, "rgba(154,88,0,.07)");
      if (d.warn_lower !== null) band(d.lower ?? y.min, d.warn_lower, "rgba(154,88,0,.07)");
      ctx.restore();
    },
  };
  // Keep the limit lines in view even when readings are far below them.
  const all = d.values.filter((v) => v !== null).concat([d.upper, d.lower, fc && fc.lstm].filter((v) => v !== null && v !== undefined));
  const span = Math.max(...all) - Math.min(...all) || 1;

  new Chart(canvas, {
    type: "line",
    data: { labels, datasets: ds },
    plugins: [zones],
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { family: "Inter", size: 12 } } },
        tooltip: {
          callbacks: {
            label: (c) => c.parsed.y === null ? null
              : `${c.dataset.label}: ${c.parsed.y.toFixed(d.decimals)} ${d.unit}`,
          },
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { font: { family: "Inter" }, maxRotation: 0, autoSkip: true } },
        y: {
          title: { display: true, text: d.unit, font: { family: "Inter", weight: "600" } }, grid: { color: "#E8ECF5" },
          suggestedMin: Math.max(0, Math.min(...all) - span * 0.1), suggestedMax: Math.max(...all) + span * 0.1,
        },
      },
    },
  });
})();
