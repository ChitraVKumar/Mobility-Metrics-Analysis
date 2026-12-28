"use strict";

const DATA = window.MOBILITY;
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const YEAR_STARTS = ["2023-12", "2024-12", "2025-12", "2026-12"];
const DAY_MS = 86400000;

const $ = (id) => document.getElementById(id);
const whole = (n) => Math.round(n).toLocaleString("en-US");
const percent = (n, digits = 0) => `${(n * 100).toFixed(digits)}%`;
const sum = (rows, key) => rows.reduce((total, row) => total + row[key], 0);
const clock = (hour) => `${String(hour).padStart(2, "0")}:00`;
const dateText = (time, options) =>
  new Date(time).toLocaleDateString("en-GB", { timeZone: "UTC", ...options });

/* ---------- Small drawing helpers. Text always goes in as text, never as HTML. ---------- */

function node(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  element.append(...children);
  return element;
}

function svg(tag, attributes = {}, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (text !== undefined) element.textContent = text;
  return element;
}

function table(headings, rows) {
  const head = node("tr", {}, ...headings.map((text) => node("th", { scope: "col" }, text)));
  const body = rows.map((row) => node("tr", {}, ...row.map((cell) => node("td", {}, String(cell)))));
  return node("table", {}, node("thead", {}, head), node("tbody", {}, ...body));
}

const tooltip = $("tooltip");

function showTooltip(x, y, title, lines) {
  tooltip.replaceChildren(node("b", {}, title), ...lines.map((line) => node("span", {}, line)));
  tooltip.hidden = false;
  const box = tooltip.getBoundingClientRect();
  const left = x + 14 + box.width > innerWidth ? x - box.width - 14 : x + 14;
  tooltip.style.left = `${Math.max(8, left)}px`;
  tooltip.style.top = `${Math.max(8, Math.min(y + 14, innerHeight - box.height - 8))}px`;
}

const hideTooltip = () => { tooltip.hidden = true; };

/** Same details on hover and on keyboard focus. */
function describe(element, title, lines) {
  element.setAttribute("tabindex", "0");
  element.setAttribute("aria-label", [title, ...lines].join(", "));
  element.addEventListener("pointermove", (event) => showTooltip(event.clientX, event.clientY, title, lines));
  element.addEventListener("focus", () => {
    const box = element.getBoundingClientRect();
    showTooltip(box.right, box.top, title, lines);
  });
  element.addEventListener("pointerleave", hideTooltip);
  element.addEventListener("blur", hideTooltip);
}

function niceStep(max) {
  const rough = max / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  return [1, 2, 2.5, 5, 10].map((n) => n * power).find((step) => step >= rough);
}

/** Line chart with one shared crosshair. `series` is [{name, css, values}]. */
function lineChart(target, { series, xTicks, title, area = false, label }) {
  // Drawn at the real width, so text stays the same size on a phone.
  const width = Math.max(300, target.clientWidth);
  const height = 260;
  const edge = { left: 62, right: 12, top: 10, bottom: 28 };
  const count = series[0].values.length;
  const max = Math.max(1, ...series.flatMap((s) => s.values));
  const step = niceStep(max);
  const top = Math.ceil(max / step) * step;
  const x = (i) => edge.left + (i / (count - 1)) * (width - edge.left - edge.right);
  const y = (v) => height - edge.bottom - (v / top) * (height - edge.top - edge.bottom);
  const chart = svg("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": label, tabindex: 0 });

  for (let value = 0; value <= top; value += step) {
    chart.append(
      svg("line", { x1: edge.left, x2: width - edge.right, y1: y(value), y2: y(value), class: value ? "gridline" : "baseline" }),
      svg("text", { x: edge.left - 8, y: y(value) + 4, "text-anchor": "end" }, whole(value)),
    );
  }
  let lastLabel = -Infinity;
  for (const { index, text } of xTicks) {
    if (x(index) - lastLabel < 58) continue;
    chart.append(svg("text", { x: x(index), y: height - 8, "text-anchor": index ? "middle" : "start" }, text));
    lastLabel = x(index);
  }
  for (const { css, values } of series) {
    const path = values.map((value, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(value).toFixed(1)}`).join("");
    if (area) chart.append(svg("path", { d: `${path}L${x(count - 1)},${y(0)}L${x(0)},${y(0)}Z`, class: "area" }));
    chart.append(svg("path", { d: path, class: `line ${css}` }));
  }

  const crosshair = svg("line", { y1: edge.top, y2: height - edge.bottom, class: "crosshair", visibility: "hidden" });
  chart.append(crosshair);
  let current = 0;
  const point = (index, clientX, clientY) => {
    current = Math.max(0, Math.min(count - 1, index));
    crosshair.setAttribute("x1", x(current));
    crosshair.setAttribute("x2", x(current));
    crosshair.setAttribute("visibility", "visible");
    showTooltip(clientX, clientY, title(current), series.map((s) => `${s.name}: ${whole(s.values[current])}`));
  };
  const pointByKey = () => {
    const box = chart.getBoundingClientRect();
    point(current, box.left + (x(current) / width) * box.width, box.top + 20);
  };
  const leave = () => { crosshair.setAttribute("visibility", "hidden"); hideTooltip(); };
  chart.addEventListener("pointermove", (event) => {
    const box = chart.getBoundingClientRect();
    const inside = ((event.clientX - box.left) / box.width) * width - edge.left;
    point(Math.round((inside / (width - edge.left - edge.right)) * (count - 1)), event.clientX, event.clientY);
  });
  chart.addEventListener("keydown", (event) => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    current = Math.max(0, Math.min(count - 1, current + move));
    pointByKey();
  });
  chart.addEventListener("focus", pointByKey);
  chart.addEventListener("pointerleave", leave);
  chart.addEventListener("blur", leave);
  target.replaceChildren(chart);
}

/* ---------- Demand ---------- */

function filters() {
  const form = new FormData($("filters"));
  return { year: Number(form.get("year")) || null, city: form.get("city") || null, rider: form.get("rider") || null };
}

const matches = (row, { year, city, rider }) =>
  (!year || row.study_year === year) && (!city || row.city === city) && (!rider || row.rider_type === rider);

function drawMonthly(chosen) {
  const inYear = ({ month }) =>
    !chosen.year || (month >= YEAR_STARTS[chosen.year - 1] && month < YEAR_STARTS[chosen.year]);
  const totals = new Map();
  for (const row of DATA.monthly) {
    if (inYear(row) && matches(row, { ...chosen, year: null })) {
      totals.set(row.month, (totals.get(row.month) || 0) + row.rides);
    }
  }
  const months = [...totals.keys()].sort();
  const name = (month, style) => dateText(`${month}-01T00:00Z`, { month: style, year: "numeric" });
  const every = months.length > 12 ? 6 : 2;
  lineChart($("monthly"), {
    series: [{ name: "Rides", css: "s1", values: months.map((month) => totals.get(month)) }],
    xTicks: months.map((month, index) => ({ index, text: name(month, "short") })).filter(({ index }) => index % every === 0),
    title: (i) => name(months[i], "long"),
    area: true,
    label: "Rides per month. Use the arrow keys to read each month.",
  });
  $("monthly-table").replaceChildren(table(["Month", "Rides"], months.map((m) => [name(m, "long"), whole(totals.get(m))])));
}

function averageWeek(chosen) {
  const days = Array(8).fill(0);
  for (const row of DATA.days) if (!chosen.year || row.study_year === chosen.year) days[row.weekday] += row.days;
  const week = WEEKDAYS.map(() => Array(24).fill(0));
  for (const row of DATA.heatmap) {
    if (matches(row, chosen)) week[row.weekday - 1][row.hour] += row.rides / days[row.weekday];
  }
  return week;
}

function drawHeatmap(week) {
  const max = Math.max(...week.flat());
  const cell = { width: 18, height: 26 };
  const chart = svg("svg", { viewBox: `0 0 ${36 + 24 * cell.width} ${22 + 7 * cell.height}`, role: "group", "aria-label": "Average rides by weekday and hour" });
  // One hue from the surface colour to blue, so it works in light and dark.
  const shade = (value) => `color-mix(in oklab, var(--s1) ${Math.round((value / max) * 100)}%, var(--surface))`;
  week.forEach((hours, day) => {
    chart.append(svg("text", { x: 0, y: day * cell.height + 17 }, WEEKDAYS[day]));
    hours.forEach((value, hour) => {
      const box = svg("rect", {
        x: 36 + hour * cell.width, y: day * cell.height, width: cell.width - 2, height: cell.height - 2, rx: 2,
        class: "cell", style: `fill: ${shade(value)}`,
      });
      describe(box, `${whole(value)} rides`, [`${WEEKDAYS[day]} ${clock(hour)}`]);
      box.setAttribute("tabindex", "-1"); // 168 tab stops would trap keyboard users; the table has every value
      chart.append(box);
    });
  });
  for (let hour = 0; hour < 24; hour += 6) {
    chart.append(svg("text", { x: 36 + hour * cell.width, y: 7 * cell.height + 16 }, clock(hour)));
  }
  $("heatmap").replaceChildren(chart);
  $("heatmap-scale").replaceChildren(
    "0", node("i", { style: "background: linear-gradient(to right in oklab, var(--surface), var(--s1)); border: 1px solid var(--grid)" }), `${whole(max)} rides an hour`,
  );
  $("heatmap-table").replaceChildren(
    table(["Hour", ...WEEKDAYS], Array.from({ length: 24 }, (_, h) => [clock(h), ...week.map((day) => whole(day[h]))])),
  );
}

function bar(name, value, share, meter = false) {
  const fill = node("span", { style: `width: ${share * 100}%` });
  return node("div", { class: "bar" }, node("p", {}, name, node("b", {}, value)), meter ? node("div", { class: "meter" }, fill) : fill);
}

function drawRoutes(chosen) {
  const rows = DATA.routes.filter(
    (row) => row.study_year === chosen.year && row.city === chosen.city && row.rider_type === chosen.rider,
  );
  const most = rows[0].rides;
  $("routes").replaceChildren(...rows.map((row) => bar(`${row.from_station} to ${row.to_station}`, whole(row.rides), row.rides / most)));
}

function drawMap(chosen) {
  const rides = new Map();
  for (const row of DATA.stationRides) {
    if ((!chosen.year || row.study_year === chosen.year) && (!chosen.rider || row.rider_type === chosen.rider)) {
      rides.set(row.station_id, (rides.get(row.station_id) || 0) + row.rides);
    }
  }
  const range = (key) => [Math.min(...DATA.stations.map((s) => s[key])), Math.max(...DATA.stations.map((s) => s[key]))];
  const [west, east] = range("lng");
  const [south, north] = range("lat");
  const width = 600;
  const pad = 26;
  const scale = (width - 2 * pad) / (east - west);
  const stretch = 1 / Math.cos((((south + north) / 2) * Math.PI) / 180);
  const height = (north - south) * scale * stretch + 2 * pad;

  const shown = DATA.stations
    .filter((s) => (!chosen.city || s.city === chosen.city) && rides.has(s.station_id))
    .map((s) => ({ ...s, rides: rides.get(s.station_id) }))
    .sort((a, b) => b.rides - a.rides); // small dots last, on top
  const most = shown[0].rides;
  const chart = svg("svg", { viewBox: `0 0 ${width} ${height}`, role: "group", "aria-label": "Map of stations", style: "max-width: 720px; margin: auto" });
  for (const station of shown) {
    const dot = svg("circle", {
      cx: pad + (station.lng - west) * scale,
      cy: pad + (north - station.lat) * scale * stretch,
      r: 4 + 14 * Math.sqrt(station.rides / most),
      class: `station ${station.role === "Morning origin" ? "s1" : "s2"}`,
    });
    describe(dot, station.station_name, [`${whole(station.rides)} departures`, station.role, station.city]);
    chart.append(dot);
  }
  $("map").replaceChildren(chart);
  $("map-table").replaceChildren(
    table(["Station", "City", "Role", "Departures"], shown.map((s) => [s.station_name, s.city, s.role, whole(s.rides)])),
  );
}

function drawDemand() {
  const chosen = filters();
  const rows = DATA.heatmap.filter((row) => matches(row, chosen));
  const total = sum(rows, "rides");
  const days = sum(DATA.days.filter((row) => !chosen.year || row.study_year === chosen.year), "days");
  const byHour = Array(24).fill(0);
  for (const row of rows) byHour[row.hour] += row.rides;
  const peak = byHour.indexOf(Math.max(...byHour));
  const members = sum(rows.filter((row) => row.rider_type === "member"), "rides");
  const tiles = [
    ["Rides", total >= 1e6 ? `${(total / 1e6).toFixed(2)}M` : whole(total)],
    ["Average per day", whole(total / days)],
    ["Taken by members", percent(members / total)],
    ["Busiest hour", `${clock(peak)} to ${clock((peak + 1) % 24)}`],
  ];
  $("tiles").replaceChildren(...tiles.map(([label, value]) => node("div", {}, node("dt", {}, label), node("dd", {}, value))));

  drawMonthly(chosen);
  drawHeatmap(averageWeek(chosen));
  drawRoutes(chosen);
  drawMap(chosen);
}

/* ---------- Forecast ---------- */

const forecastStart = Date.parse(`${DATA.forecast.start}T00:00Z`);
const lastWeek = DATA.forecast.actual.length / 24 - 7;
let weekOffset = 0;

function drawForecast() {
  const from = weekOffset * 24;
  const actual = DATA.forecast.actual.slice(from, from + 168);
  const predicted = DATA.forecast.predicted.slice(from, from + 168);
  const timeAt = (i) => forecastStart + weekOffset * DAY_MS + i * 3600000;
  const miss = actual.reduce((total, value, i) => total + Math.abs(value - predicted[i]), 0);
  const total = actual.reduce((a, b) => a + b, 0);
  const long = { day: "numeric", month: "long", year: "numeric" };

  $("week").value = new Date(timeAt(0)).toISOString().slice(0, 10);
  $("week-back").disabled = weekOffset === 0;
  $("week-next").disabled = weekOffset === lastWeek;
  $("week-title").textContent = `Rides per hour, week from ${dateText(timeAt(0), long)}. Error share this week: ${percent(miss / total)}`;

  const name = (i) => `${dateText(timeAt(i), { weekday: "short", day: "numeric", month: "short" })}, ${clock(i % 24)}`;
  lineChart($("forecast"), {
    series: [{ name: "Actual", css: "s1", values: actual }, { name: "Forecast", css: "s2", values: predicted }],
    xTicks: Array.from({ length: 7 }, (_, d) => ({ index: d * 24, text: dateText(timeAt(d * 24), { weekday: "short", day: "numeric" }) })),
    title: name,
    label: "Actual and forecast rides per hour. Use the arrow keys to read each hour.",
  });
  $("forecast-table").replaceChildren(table(["Hour", "Actual", "Forecast"], actual.map((value, i) => [name(i), whole(value), whole(predicted[i])])));
}

function goToWeek(offset) {
  weekOffset = Math.max(0, Math.min(lastWeek, offset));
  drawForecast();
}

/* ---------- Morning plans ---------- */

function drawPlans() {
  const bikes = Number($("bikes").value);
  $("bikes-out").textContent = bikes;
  $("plans").replaceChildren(
    ...DATA.plans
      .filter((row) => row.bikes === bikes)
      .sort((a, b) => b.coverage - a.coverage)
      .map((row) => bar(row.plan, percent(row.coverage), row.coverage, true)),
  );
}

/* ---------- Start ---------- */

$("filters").addEventListener("change", drawDemand);
$("filters").addEventListener("submit", (event) => event.preventDefault());
$("week").min = DATA.forecast.start;
$("week").max = new Date(forecastStart + lastWeek * DAY_MS).toISOString().slice(0, 10);
$("week").addEventListener("change", (event) => {
  const picked = Date.parse(`${event.target.value}T00:00Z`);
  if (!Number.isNaN(picked)) goToWeek(Math.round((picked - forecastStart) / DAY_MS));
});
$("week-back").addEventListener("click", () => goToWeek(weekOffset - 7));
$("week-next").addEventListener("click", () => goToWeek(weekOffset + 7));
$("bikes").addEventListener("input", drawPlans);

$("scores").replaceChildren(
  table(
    ["Method", "Error share", "Average miss (rides an hour)", "R²"],
    DATA.scores.map((row) => [row.model, percent(row.wape, 1), row.mae.toFixed(1), row.r2.toFixed(2)]),
  ),
);

let lastWidth = innerWidth;
addEventListener("resize", () => {
  if (innerWidth === lastWidth) return; // phones fire resize when the address bar hides
  lastWidth = innerWidth;
  drawDemand();
  drawForecast();
});

drawDemand();
goToWeek((Date.parse("2026-09-14T00:00Z") - forecastStart) / DAY_MS);
drawPlans();
