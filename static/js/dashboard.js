(() => {
  const dataElement = document.getElementById("visualization-data");
  if (!dataElement) return;

  const data = JSON.parse(dataElement.textContent);
  const colors = { before: "#56d4ff", after: "#5ee2a0", removed: "#ffcc70" };
  const layoutBase = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#ebf4ff", family: "Inter, sans-serif" },
    margin: { l: 54, r: 24, t: 20, b: 62 },
    legend: { orientation: "h", y: -0.24 },
    xaxis: { gridcolor: "rgba(133,179,255,0.12)", zerolinecolor: "rgba(133,179,255,0.2)" },
    yaxis: { gridcolor: "rgba(133,179,255,0.12)", zerolinecolor: "rgba(133,179,255,0.2)" }
  };
  const plotConfig = { responsive: true, displaylogo: false };

  function showMessage(id, message) {
    const element = document.getElementById(id);
    if (element) element.innerHTML = `<div class="chart-empty">${message}</div>`;
  }

  function plot(id, traces, layout) {
    if (!window.Plotly) {
      showMessage(id, "Interactive charts are unavailable. Check your connection and reload.");
      return;
    }
    const element = document.getElementById(id);
    if (!element) return;
    try {
      window.Plotly.newPlot(element, traces, { ...layoutBase, ...layout }, plotConfig)
        .catch(() => showMessage(id, "This chart could not be rendered for this dataset."));
    } catch (error) {
      showMessage(id, "This chart could not be rendered for this dataset.");
    }
  }

  function setOptions(id, values) {
    const select = document.getElementById(id);
    select.replaceChildren();
    values.forEach((value) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    });
    return select;
  }

  function renderMissing() {
    const rows = data.missing.columns;
    if (!rows.length) return showMessage("missing-chart", "No comparable columns are available.");
    plot("missing-chart", [
      {
        type: "bar", name: "Original", x: rows.map((row) => row.column),
        y: rows.map((row) => row.before), marker: { color: colors.before },
        customdata: rows.map((row) => row.before_pct),
        hovertemplate: "%{x}<br>Missing: %{y}<br>Rate: %{customdata}%<extra>Original</extra>"
      },
      {
        type: "bar", name: "Cleaned", x: rows.map((row) => row.column),
        y: rows.map((row) => row.after), marker: { color: colors.after },
        customdata: rows.map((row) => row.after_pct),
        hovertemplate: "%{x}<br>Missing: %{y}<br>Rate: %{customdata}%<extra>Cleaned</extra>"
      }
    ], { barmode: "group", yaxis: { ...layoutBase.yaxis, title: "Missing values" }, xaxis: { ...layoutBase.xaxis, tickangle: -30 } });
  }

  function renderDuplicates() {
    plot("duplicate-chart", [{
      type: "bar",
      x: ["Original duplicates", "Cleaned duplicates", "Removed by pipeline"],
      y: [data.duplicates.before, data.duplicates.after, data.duplicates.removed],
      marker: { color: [colors.before, colors.after, colors.removed] },
      hovertemplate: "%{x}: %{y}<extra></extra>"
    }], { showlegend: false, yaxis: { ...layoutBase.yaxis, title: "Duplicate rows" } });
  }

  function renderStructure() {
    const s = data.structure;
    const groups = [
      ["Rows", s.rows_before, s.rows_after],
      ["Columns", s.columns_before, s.columns_after],
      ["Numerical", s.numeric_before, s.numeric_after],
      ["Categorical", s.categorical_before, s.categorical_after],
      ["Boolean", s.boolean_before, s.boolean_after],
      ["Missing values", s.missing_before, s.missing_after],
      ["Duplicate rows", s.duplicates_before, s.duplicates_after]
    ];
    plot("structure-chart", [
      { type: "bar", name: "Original", x: groups.map((row) => row[0]), y: groups.map((row) => row[1]), marker: { color: colors.before } },
      { type: "bar", name: "Cleaned", x: groups.map((row) => row[0]), y: groups.map((row) => row[2]), marker: { color: colors.after } }
    ], { barmode: "group" });
  }

  function formatStat(value) {
    return value === null || value === undefined ? "—" : Number(value).toLocaleString(undefined, { maximumFractionDigits: 3 });
  }

  function renderNumeric(column, drawHistogram = true, drawBox = true) {
    if (!column || !data.numerical[column]) {
      if (drawHistogram) {
        showMessage("histogram-chart", "No usable numerical data is available.");
        document.getElementById("numeric-stats").replaceChildren();
      }
      if (drawBox) showMessage("box-chart", "No usable numerical data is available.");
      return;
    }
    const profile = data.numerical[column];
    if (drawHistogram) {
      const histogram = profile.histogram;
      const centers = histogram.edges.slice(0, -1).map((edge, index) => (edge + histogram.edges[index + 1]) / 2);
      const widths = histogram.edges.slice(0, -1).map((edge, index) => histogram.edges[index + 1] - edge);
      plot("histogram-chart", [
        { type: "bar", name: "Original", x: centers, y: histogram.before, width: widths, marker: { color: colors.before, opacity: 0.62 }, hovertemplate: "Range center: %{x}<br>Count: %{y}<extra>Original</extra>" },
        { type: "bar", name: "Cleaned", x: centers, y: histogram.after, width: widths, marker: { color: colors.after, opacity: 0.62 }, hovertemplate: "Range center: %{x}<br>Count: %{y}<extra>Cleaned</extra>" }
      ], { barmode: "overlay", xaxis: { ...layoutBase.xaxis, title: column }, yaxis: { ...layoutBase.yaxis, title: "Rows" } });

      const fields = ["count", "mean", "median", "min", "max", "std"];
      const container = document.getElementById("numeric-stats");
      container.replaceChildren();
      ["Original", "Cleaned"].forEach((state) => {
        const stats = profile[state === "Original" ? "before" : "after"].stats;
        const group = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = state;
        group.appendChild(heading);
        fields.forEach((field) => {
          const item = document.createElement("span");
          item.textContent = `${field}: ${formatStat(stats && stats[field])}`;
          group.appendChild(item);
        });
        container.appendChild(group);
      });
    }

    if (drawBox) {
      const boxTraces = [];
      [["Original", profile.before.box, colors.before], ["Cleaned", profile.after.box, colors.after]].forEach(([name, box, color]) => {
        if (!box) return;
        boxTraces.push({
          type: "box", name, x: [name], q1: [box.q1], median: [box.median], q3: [box.q3],
          lowerfence: [box.lowerfence], upperfence: [box.upperfence],
          customdata: [[box.q3 - box.q1]],
          boxpoints: false, fillcolor: `${color}55`, line: { color },
          hovertemplate: "%{x}<br>Lower whisker: %{lowerfence}<br>Q1: %{q1}<br>Median: %{median}<br>Q3: %{q3}<br>IQR: %{customdata[0]}<br>Upper whisker: %{upperfence}<extra></extra>"
        });
        if (box.outliers.length) {
          boxTraces.push({
            type: "scatter", mode: "markers", name: `${name} potential outliers`,
            x: box.outliers.map(() => name), y: box.outliers,
            marker: { color, size: 6, opacity: 0.75 },
            hovertemplate: "%{x} potential outlier: %{y}<extra></extra>"
          });
        }
      });
      if (boxTraces.length) {
        plot("box-chart", boxTraces, { yaxis: { ...layoutBase.yaxis, title: column }, boxmode: "group" });
      } else {
        showMessage("box-chart", "No usable numerical data is available.");
      }
    }
  }

  function renderCorrelations() {
    const correlation = data.correlation;
    if (correlation.columns.length < 2) {
      showMessage("correlation-before", "At least two usable numerical columns are needed.");
      showMessage("correlation-after", "At least two usable numerical columns are needed.");
      return;
    }
    const common = { x: correlation.columns, y: correlation.columns, zmin: -1, zmax: 1, colorscale: "RdBu", reversescale: true, colorbar: { title: "r" }, hovertemplate: "%{y} × %{x}<br>Correlation: %{z:.3f}<extra></extra>" };
    const heatmapLayout = {
      margin: { l: 95, r: 18, t: 12, b: 80 },
      xaxis: { ...layoutBase.xaxis, type: "category" },
      yaxis: { ...layoutBase.yaxis, type: "category", autorange: "reversed" }
    };
    plot("correlation-before", [{ type: "heatmap", ...common, z: correlation.before }], heatmapLayout);
    plot("correlation-after", [{ type: "heatmap", ...common, z: correlation.after }], heatmapLayout);
    if (correlation.limited) {
      document.getElementById("correlation-note").textContent = `Heatmaps show the first ${correlation.columns.length} numerical columns to keep the comparison responsive.`;
    }
  }

  function renderScatter() {
    const columns = data.scatter_columns;
    const xSelect = setOptions("scatter-x", columns);
    const ySelect = setOptions("scatter-y", columns);
    const note = document.getElementById("scatter-note");
    note.textContent = data.scatter_columns_limited
      ? `Scatter selectors include the first ${columns.length} numerical columns. At most ${data.scatter_limited.toLocaleString()} rows per dataset are sampled for plotting.`
      : `Hover and zoom to inspect; at most ${data.scatter_limited.toLocaleString()} rows per dataset are sampled for plotting.`;
    if (columns.length > 1) ySelect.selectedIndex = 1;
    const draw = () => {
      const x = xSelect.value;
      const y = ySelect.value;
      if (!x || !y || x === y) return showMessage("scatter-chart", "Choose two different numerical columns.");
      const before = data.scatter.before;
      const after = data.scatter.after;
      const points = (rows) => rows[x].map((value, index) => [value, rows[y][index]]).filter((point) => point[0] !== null && point[1] !== null);
      const beforePoints = points(before);
      const afterPoints = points(after);
      plot("scatter-chart", [
          { type: "scattergl", mode: "markers", name: "Original", x: beforePoints.map((point) => point[0]), y: beforePoints.map((point) => point[1]), marker: { color: colors.before, size: 7, opacity: 0.65 }, hovertemplate: "x: %{x}<br>y: %{y}<extra>Original</extra>" },
          { type: "scattergl", mode: "markers", name: "Cleaned", x: afterPoints.map((point) => point[0]), y: afterPoints.map((point) => point[1]), marker: { color: colors.after, size: 7, opacity: 0.65 }, hovertemplate: "x: %{x}<br>y: %{y}<extra>Cleaned</extra>" }
      ], { xaxis: { ...layoutBase.xaxis, title: x }, yaxis: { ...layoutBase.yaxis, title: y } });
    };
    if (!columns.length) return showMessage("scatter-chart", "No usable numerical columns are available.");
    xSelect.addEventListener("change", draw);
    ySelect.addEventListener("change", draw);
    draw();
  }

  function renderCategories() {
    const columns = data.categorical_columns;
    const select = setOptions("category-select", columns);
    const note = document.getElementById("category-note");
    const draw = () => {
      const column = select.value;
      const values = data.categories[column];
      if (!values) return showMessage("category-chart", "No categorical columns are available.");
      const labels = [...new Set([...values.before.labels, ...values.after.labels])];
      plot("category-chart", [
        { type: "bar", name: "Original", x: labels, y: labels.map((label) => values.before.counts[values.before.labels.indexOf(label)] || 0), marker: { color: colors.before } },
        { type: "bar", name: "Cleaned", x: labels, y: labels.map((label) => values.after.counts[values.after.labels.indexOf(label)] || 0), marker: { color: colors.after } }
      ], { barmode: "group", xaxis: { ...layoutBase.xaxis, title: column, tickangle: -25 }, yaxis: { ...layoutBase.yaxis, title: "Rows" } });
      note.textContent = values.before.limited || values.after.limited
        ? `Showing up to ${data.category_limit} most frequent categories per dataset; the full category count is ${values.before.total_categories} before and ${values.after.total_categories} after cleaning.`
        : "All categories are shown.";
    };
    if (!columns.length) return showMessage("category-chart", "No categorical columns are available.");
    select.addEventListener("change", draw);
    draw();
  }

  function renderSummary() {
    const structure = data.structure;
    const rowsRemoved = structure.rows_before - structure.rows_after;
    const summary = document.getElementById("final-summary");
    const rowChange = rowsRemoved > 0
      ? `${rowsRemoved} row(s) were removed: ${data.row_changes.duplicates_removed} exact duplicates and ${data.row_changes.outlier_rows_removed} IQR outlier-filtered row(s).`
      : "No rows were removed by duplicate removal or the IQR filter.";
    const columnChange = structure.columns_before === structure.columns_after
      ? "The column count is unchanged."
      : `Column count changed from ${structure.columns_before} to ${structure.columns_after}.`;
    const scoreChange = data.quality.after - data.quality.before;
    const scoreText = `The completeness/uniqueness heuristic moved from ${data.quality.before}% to ${data.quality.after}% (${scoreChange >= 0 ? "+" : ""}${scoreChange} points).`;
    summary.textContent = `${rowChange} ${data.missing.handled} missing cell(s) were imputed; net missing values changed from ${data.missing.total_before} to ${data.missing.total_after}. ${columnChange} ${scoreText}`;
  }

  renderMissing();
  renderDuplicates();
  renderStructure();
  renderCorrelations();
  renderScatter();
  renderCategories();
  renderSummary();

  const numericColumns = data.numeric_columns;
  if (!numericColumns.length) {
    showMessage("histogram-chart", "No numerical columns are available.");
    showMessage("box-chart", "No numerical columns are available.");
  } else {
    const numericSelect = setOptions("numeric-select", numericColumns);
    const boxSelect = setOptions("box-select", numericColumns);
    const updateNumeric = () => renderNumeric(numericSelect.value, true, false);
    const updateBox = () => renderNumeric(boxSelect.value, false, true);
    numericSelect.addEventListener("change", updateNumeric);
    boxSelect.addEventListener("change", updateBox);
    updateNumeric();
    updateBox();
  }
})();
