/* Dashboard: high and medium readings per month (stacked bars). */
(function () {
  "use strict";
  var el = document.getElementById("monthly-chart");
  var src = document.getElementById("monthly-data");
  if (!el || !src || !window.Chart) return;
  var d = JSON.parse(src.textContent);
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#5A6478";
  new Chart(el, {
    type: "bar",
    data: {
      labels: d.labels.map(function (l) { return l.split(" ")[0]; }),
      datasets: [
        { label: "High (outside limit)", data: d.high, backgroundColor: "#C21F28", borderRadius: 2, maxBarThickness: 28 },
        { label: "Medium (near limit)", data: d.medium, backgroundColor: "#E0A23A", borderRadius: 2, maxBarThickness: 28 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: { stacked: true, beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#E8ECF5" },
             title: { display: true, text: "Readings" } }
      },
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 12, boxHeight: 12 } },
        tooltip: {
          callbacks: {
            title: function (items) { return d.labels[items[0].dataIndex]; },
            footer: function (items) {
              var i = items[0].dataIndex, t = d.total[i];
              return t ? t + " reading" + (t === 1 ? "" : "s") + " in total" : "No readings";
            }
          }
        }
      }
    }
  });
})();
