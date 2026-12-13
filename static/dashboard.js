const svgNamespace = "http://www.w3.org/2000/svg";
const chartDataElement = document.querySelector("#dashboard-data");

if (!(chartDataElement instanceof HTMLScriptElement)) {
  throw new Error("The dashboard chart data is missing.");
}

const chartData = JSON.parse(chartDataElement.textContent || "{}");

function svgElement(name, attributes, text) {
  const element = document.createElementNS(svgNamespace, name);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, String(value));
  }
  if (text !== undefined) {
    element.textContent = text;
  }
  return element;
}

function drawLineChart(id, rows, labelKey) {
  const svg = document.querySelector(`#${id}`);
  if (!(svg instanceof SVGSVGElement)) {
    throw new Error(`Missing chart element: ${id}`);
  }
  svg.replaceChildren();
  svg.setAttribute("viewBox", "0 0 720 300");

  if (!rows.length) {
    svg.append(svgElement("text", { x: 360, y: 150, "text-anchor": "middle" }, "No data for this selection"));
    return;
  }

  const color = getComputedStyle(document.body).getPropertyValue("--blue").trim();
  const values = rows.map((row) => Number(row.avg_passengers));
  const maximum = Math.max(...values, 1);
  const left = 62;
  const top = 18;
  const width = 632;
  const height = 220;
  const baseline = top + height;

  for (let tick = 0; tick <= 4; tick += 1) {
    const y = top + (height * tick) / 4;
    const value = maximum * (1 - tick / 4);
    svg.append(
      svgElement("line", { x1: left, y1: y, x2: left + width, y2: y, class: "chart-gridline" }),
      svgElement("text", { x: left - 10, y: y + 4, "text-anchor": "end", class: "chart-label" }, value.toFixed(0)),
    );
  }

  const points = rows.map((row, index) => {
    const x = rows.length === 1 ? left + width / 2 : left + (width * index) / (rows.length - 1);
    const y = baseline - (height * Number(row.avg_passengers)) / maximum;
    return { x, y, label: String(row[labelKey]) };
  });
  svg.append(
    svgElement("polyline", {
      points: points.map((point) => `${point.x},${point.y}`).join(" "),
      fill: "none",
      stroke: color,
      "stroke-width": 3,
      "stroke-linejoin": "round",
      "stroke-linecap": "round",
    }),
  );
  const labelStep = Math.max(1, Math.ceil(rows.length / 9));
  points.forEach((point, index) => {
    svg.append(svgElement("circle", { cx: point.x, cy: point.y, r: 3.5, fill: color }));
    if (index % labelStep === 0 || index === points.length - 1) {
      const label = labelKey === "operating_month" ? point.label.slice(2) : point.label;
      svg.append(
        svgElement(
          "text",
          { x: point.x, y: baseline + 22, "text-anchor": "middle", class: "chart-label" },
          label,
        ),
      );
    }
  });
}

function drawBarChart(id, rows, labelKey, valueKey, suffix = "") {
  const svg = document.querySelector(`#${id}`);
  if (!(svg instanceof SVGSVGElement)) {
    throw new Error(`Missing chart element: ${id}`);
  }
  svg.replaceChildren();
  svg.setAttribute("viewBox", "0 0 720 300");

  if (!rows.length) {
    svg.append(svgElement("text", { x: 360, y: 150, "text-anchor": "middle" }, "No data for this selection"));
    return;
  }

  const color = getComputedStyle(document.body).getPropertyValue("--blue").trim();
  const maximum = Math.max(...rows.map((row) => Number(row[valueKey])), 1);
  const rowHeight = 250 / rows.length;
  const labelWidth = 100;
  const barWidth = 500;
  rows.forEach((row, index) => {
    const y = 16 + index * rowHeight;
    const value = Number(row[valueKey]);
    const width = (barWidth * value) / maximum;
    svg.append(
      svgElement("text", { x: labelWidth - 10, y: y + rowHeight * 0.68, "text-anchor": "end", class: "chart-label" }, String(row[labelKey])),
      svgElement("rect", { x: labelWidth, y: y + rowHeight * 0.2, width, height: rowHeight * 0.55, rx: 3, fill: color }),
      svgElement("text", { x: labelWidth + width + 8, y: y + rowHeight * 0.68, class: "chart-label" }, `${value.toFixed(1)}${suffix}`),
    );
  });
}

drawLineChart("monthly-chart", chartData.monthly, "operating_month");
drawLineChart("hourly-chart", chartData.hourly, "operating_hour");
drawBarChart("lines-chart", chartData.lines, "line_id", "avg_passengers");
drawBarChart("stops-chart", chartData.stops, "stop_id", "avg_passengers");
drawBarChart("directions-chart", chartData.directions, "trip_direction", "avg_load_pct", "%");

document.querySelectorAll("[data-table-search]").forEach((input) => {
  if (!(input instanceof HTMLInputElement)) {
    return;
  }
  const tableBody = document.getElementById(input.dataset.tableSearch || "");
  if (!(tableBody instanceof HTMLTableSectionElement)) {
    throw new Error(`Missing table body for ${input.dataset.tableSearch}.`);
  }
  input.addEventListener("input", () => {
    const query = input.value.trim().toLocaleLowerCase();
    tableBody.querySelectorAll("tr").forEach((row) => {
      row.hidden = !row.textContent.toLocaleLowerCase().includes(query);
    });
  });
});
