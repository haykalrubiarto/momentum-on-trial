const $ = id => document.getElementById(id);
const { variants, growth, blocks, development, locked } = DATA;
const tests = development.tests;
const ratios = variants.map(v => v.information_ratio);
const winner = ratios.indexOf(Math.max(...ratios));
const order = ratios.map((_, i) => i).sort((a, b) => ratios[b] - ratios[a]);
const luckLine = tests.best_expected_from_luck;
const BLUE = "#257de0", PALE = "#c9d3df", ORANGE = "#f47230", PEACH = "#fbcfb6", INK = "#191919", EVEN = "#737d8a";
let current = winner;

const minus = text => text.replace("-", "−");
const num = x => minus((Math.abs(x) < 0.005 ? 0 : x).toFixed(2));
const pct = x => minus((Math.abs(x) < 0.0005 ? 0 : x * 100).toFixed(1)) + "%";
const times = x => x.toFixed(1) + "x";
const dollars = x => "$" + (x / 1000).toFixed(2);

const SETTINGS = [
  { key: "lookback", name: "Look back over", options: [[3, "3 mo"], [6, "6 mo"], [9, "9 mo"], [12, "12 mo"]], wide: true },
  { key: "held", name: "ETFs held", options: [[2, "2"], [3, "3"], [4, "4"], [5, "5"]], wide: true },
  { key: "skip", name: "Skip the latest month", options: [[0, "No"], [1, "Yes"]] },
  { key: "cash_filter", name: "Go to cash when falling behind it", options: [[false, "No"], [true, "Yes"]] },
  { key: "signal", name: "Rank by", options: [["return", "Return"], ["risk_adjusted", "Return per unit of risk"]], wide: true },
  { key: "weighting", name: "Weights", options: [["equal", "Equal"], ["inverse_vol", "Less in riskier ETFs"]], wide: true },
];
const describe = v => `${v.lookback}-month lookback${v.skip ? ", skipping the latest" : ""}, ${v.held} ETFs held`;

function node(tag, attributes = {}, text) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attributes)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
function canvas(holder, height, label) {
  const width = holder.clientWidth;
  const svg = node("svg", { viewBox: `0 0 ${width} ${height}`, height, role: "img", "aria-label": label });
  holder.replaceChildren(svg);
  return { svg, width, add: (...a) => svg.appendChild(node(...a)) };
}
function showTip(event, text) {
  const tip = $("tip");
  tip.textContent = text;
  tip.hidden = false;
  const x = Math.min(event.clientX + 14, document.documentElement.clientWidth - tip.offsetWidth - 8);
  const y = event.clientY - tip.offsetHeight - 14;
  tip.style.transform = `translate(${Math.max(8, x)}px, ${y < 8 ? event.clientY + 20 : y}px)`;
}
const hideTip = () => { $("tip").hidden = true; };
addEventListener("scroll", hideTip, { passive: true });

// Stacks one dot per value above its place on the axis. Returns the dots with their positions.
function dotField(holder, values, { low, high, colour, label, drop, headroom = 86 }) {
  const narrow = holder.clientWidth < 600;
  const bins = Math.round((high - low) / (narrow ? 0.034 : 0.016));
  const size = holder.clientWidth / bins;
  const stacks = Array(bins).fill(0);
  const dots = values.map((value, i) => ({ value, i })).sort((a, b) => a.value - b.value).map(d => {
    const bin = Math.max(0, Math.min(bins - 1, Math.floor((d.value - low) / (high - low) * bins)));
    return { ...d, bin, level: stacks[bin]++ };
  });
  const base = headroom + Math.max(...stacks, 8) * size;
  const { width, add } = canvas(holder, base + 30, label);
  const x = value => (value - low) / (high - low) * width;
  add("line", { x1: 0, x2: width, y1: base, y2: base, stroke: "#b4bdc9" });
  for (let t = Math.ceil(low * 5 + 0.2) / 5; t < high - 0.02; t += 0.2) add("text", { class: "tick", x: x(t), y: base + 22, "text-anchor": "middle" }, minus(Math.abs(t) < 0.01 ? "0" : t.toFixed(1)));
  const rule = (value, colour, top, dash) => add("line", { x1: x(value), x2: x(value), y1: top, y2: base, stroke: colour, "stroke-width": dash ? 2 : 1, ...(dash && { "stroke-dasharray": "6 4" }) });
  const place = dots.map(d => {
    const cx = (d.bin + 0.5) * size, cy = base - (d.level + 0.5) * size;
    const circle = add("circle", { cx, cy, r: size * 0.43, fill: colour(d.i) });
    if (drop) { circle.classList.add("drop"); circle.style.animationDelay = `${d.bin * 6 + d.level * 12}ms`; }
    return { ...d, cx, cy, circle };
  });
  return { dots: place, x, width, base, add, rule, narrow };
}

function drawField() {
  const field = dotField($("field"), ratios, {
    low: -0.56, high: 0.48, colour: i => i === current ? BLUE : PALE,
    label: `Dot plot of the information ratios of 256 momentum strategies. ${development.variants_beating_benchmark} are above zero. The best reached ${num(ratios[winner])}, against ${num(luckLine)} expected from luck. The settings below reach every dot.`,
  });
  const { x, add, rule, base, dots, narrow } = field;
  rule(0, "#5c6470", 40);
  add("text", { x: x(0) - 8, y: 52, "text-anchor": "end" }, "Equal weight");
  rule(luckLine, ORANGE, 0, true);
  ["Best expected from", "256 tries with no skill:", num(luckLine)].forEach((line, i) =>
    add("text", { x: x(luckLine) - 9, y: 12 + i * 18, "text-anchor": "end" }, line));
  const best = dots.find(d => d.i === winner), chosen = dots.find(d => d.i === current);
  add("circle", { cx: chosen.cx, cy: chosen.cy, r: Math.max(chosen.circle.getAttribute("r") * 1.35, 7), fill: BLUE, stroke: "#fff", "stroke-width": 2 });
  const lift = base - (narrow ? 58 : 84);
  add("line", { x1: best.cx, x2: best.cx, y1: lift + 6, y2: best.cy - 11, stroke: INK });
  add("text", { class: "halo", x: best.cx - 6, y: lift }, `Winner: ${num(ratios[winner])}`);

  const svg = $("field").firstChild;
  const nearest = event => {
    const box = svg.getBoundingClientRect(), px = event.clientX - box.left, py = event.clientY - box.top;
    let closest, shortest = 30; // further than 30 pixels from every dot counts as pointing at none
    for (const d of dots) {
      const distance = Math.hypot(d.cx - px, d.cy - py);
      if (distance < shortest) { shortest = distance; closest = d; }
    }
    return closest;
  };
  let lit;
  const unlight = () => { lit?.circle.setAttribute("fill", PALE); lit = null; };
  svg.addEventListener("pointermove", event => {
    const d = nearest(event);
    unlight();
    if (!d) return hideTip();
    if (d.i !== current) { lit = d; d.circle.setAttribute("fill", "#84b9f3"); }
    showTip(event, `${num(d.value)}\n${describe(variants[d.i])}`);
  });
  svg.addEventListener("pointerleave", () => { unlight(); hideTip(); });
  svg.addEventListener("click", event => { const d = nearest(event); if (d) select(d.i); });
}

// Lines of month-end growth. Month 0 is June 2008, when every portfolio starts with $1.
const monthName = i => new Date(Date.UTC(2008, 5 + i, 1)).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
function lineChart(holder, lines, { label, top, step, from = 0 }) {
  const height = holder.clientWidth < 600 ? 260 : 340, left = 46, foot = height - 28, head = 12;
  const { svg, width, add } = canvas(holder, height, label);
  const count = lines[0].values.length;
  const x = i => left + i / (count - 1) * (width - left - 4);
  const y = v => foot - (v - 500) / (top - 500) * (foot - head);
  for (let v = 500; v <= top; v += step) {
    add("line", { x1: left, x2: width - 4, y1: y(v), y2: y(v), stroke: v === 500 ? "#b4bdc9" : "#e3e8ee" });
    add("text", { class: "tick", x: 0, y: y(v) + 4 }, "$" + (v / 1000).toFixed(step < 500 ? 2 : 1));
  }
  const every = Math.ceil(48 / (width / (count / 12)));
  const january = year => (year - 2008) * 12 - 6 - from; // plotted at the December close
  for (let year = from ? 2021 : 2010; january(year) < count - 4; year += every) add("text", { class: "tick", x: x(january(year)), y: height - 6, "text-anchor": "middle" }, year);
  for (const line of lines) add("polyline", { points: line.values.map((v, i) => `${x(i)},${y(v)}`).join(" "), fill: "none", stroke: line.colour, "stroke-width": 2.25, "stroke-linejoin": "round" });
  const cross = add("line", { y1: head, y2: foot, stroke: "#5c6470", visibility: "hidden" });
  const show = (i, event) => {
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    showTip(event, [i ? monthName(from + i) : "Start", ...lines.map(l => `${dollars(l.values[i])}  ${l.name}`)].join("\n"));
  };
  const clear = () => { cross.setAttribute("visibility", "hidden"); hideTip(); };
  const clamp = i => Math.max(0, Math.min(count - 1, i));
  const monthAt = event => {
    const across = event.clientX - svg.getBoundingClientRect().left - left; // pixels from the first month
    const share = across / (width - left - 4);
    return clamp(Math.round(share * (count - 1)));
  };
  svg.addEventListener("pointermove", event => show(monthAt(event), event));
  svg.addEventListener("pointerleave", clear);
  svg.addEventListener("blur", clear);
  svg.setAttribute("tabindex", 0);
  let at = count - 1;
  svg.addEventListener("keydown", e => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    at = clamp(at + (e.key === "ArrowLeft" ? -1 : 1));
    const box = svg.getBoundingClientRect();
    show(at, { clientX: box.left + x(at), clientY: box.top + 80 });
  });
}
function legend(holder, lines) {
  holder.replaceChildren(...lines.map(l => {
    const item = document.createElement("span"), key = document.createElement("i");
    key.style.background = l.colour;
    item.append(key, l.name);
    return item;
  }));
}
function rows(body, table) {
  body.replaceChildren(...table.map(([name, ...cells]) => {
    const row = document.createElement("tr"), head = document.createElement("th");
    head.scope = "row"; head.textContent = name; row.append(head);
    for (const cell of cells) row.insertCell().textContent = cell;
    return row;
  }));
}
const MEASURES = [["Annual return", "annual_return", pct], ["Volatility", "volatility", pct], ["Sharpe ratio over cash", "sharpe", num], ["Maximum drawdown", "max_drawdown", pct], ["Yearly turnover, buys plus sells", "yearly_turnover", times]];

function drawStrategy() {
  const v = variants[current], rank = order.indexOf(current) + 1;
  const position = rank === 1 ? "The winner" : `Ranked ${rank} of 256`;
  const verdict = v.information_ratio > 0
    ? `It beat equal weight for the risk it took, but luck alone would be expected to produce a ${num(luckLine)}.`
    : "It lost to equal weight for the risk it took.";
  $("standing").textContent = `${position}, with an information ratio of ${num(v.information_ratio)}. ${verdict}`;
  const lines = [{ name: "This strategy", values: growth[current], colour: BLUE }, { name: "Equal weight", values: DATA.benchmark_growth.slice(0, growth[0].length), colour: EVEN }];
  legend($("legend"), lines);
  lineChart($("growth"), lines, { label: `Growth of $1 from July 2008 to December 2019: this strategy reached ${dollars(lines[0].values.at(-1))}, equal weight ${dollars(lines[1].values.at(-1))}.`, top: highest, step: 500 });
  rows($("figures"), MEASURES.map(([name, key, format]) => [name, format(v[key]), format(development.benchmark[key])]));
  $("reset").disabled = current === winner;
}
const highest = Math.ceil(Math.max(...growth.flat()) / 500) * 500; // one scale for every strategy, so they compare

function choices(holder, name, options, checked, onpick) {
  const box = document.createElement("div");
  box.className = "options";
  for (const [value, text] of options) {
    const label = document.createElement("label"), input = document.createElement("input");
    Object.assign(input, { type: "radio", name, value, checked: value === checked });
    input.addEventListener("change", () => onpick(value));
    label.append(input, text);
    box.append(label);
  }
  holder.append(box);
}
function select(i) {
  current = i;
  for (const { key } of SETTINGS) $("settings").elements[key].value = String(variants[i][key]);
  drawField();
  drawStrategy();
}
for (const { key, name, options, wide } of SETTINGS) {
  const set = document.createElement("fieldset"), title = document.createElement("legend");
  title.textContent = name;
  if (wide) set.className = "wide";
  set.append(title);
  choices(set, key, options, variants[winner][key], value => {
    const wanted = { ...variants[current], [key]: value };
    select(variants.findIndex(v => SETTINGS.every(s => v[s.key] === wanted[s.key])));
  });
  $("settings").append(set);
}
const reset = Object.assign(document.createElement("button"), { type: "button", id: "reset", textContent: "Back to the winner" });
reset.addEventListener("click", () => select(winner));
$("settings").append(reset);

// Test 1. Draws come from a normal distribution centred on zero with the spread of the 256 real ratios.
const average = ratios.reduce((a, b) => a + b) / ratios.length;
const spread = Math.sqrt(ratios.reduce((a, r) => a + (r - average) ** 2, 0) / (ratios.length - 1));
const normal = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
let tries = 256, batch = [], drawn = 0, beaten = 0;
function drawLuck(drop) {
  const best = Math.max(...batch), top = batch.indexOf(best);
  const { x, add, rule, dots } = dotField($("luckfield"), batch, {
    low: -0.66, high: 0.72, drop, headroom: 64, colour: i => i === top ? ORANGE : PEACH,
    label: `Simulated: ${tries} strategies with no skill. The luckiest reached ${num(best)}; my winner reached ${num(ratios[winner])}.`,
  });
  rule(ratios[winner], BLUE, 0);
  add("text", { x: x(ratios[winner]) - 8, y: 12, "text-anchor": "end" }, `My winner: ${num(ratios[winner])}`);
  const d = dots.find(d => d.i === top), side = d.cx > x(0.45) ? "end" : d.cx < x(-0.3) ? "start" : "middle";
  add("line", { x1: d.cx, x2: d.cx, y1: 46, y2: d.cy - 10, stroke: INK });
  add("text", { x: d.cx, y: 40, "text-anchor": side }, `Luckiest: ${num(best)}`);
}
function draw() {
  batch = Array.from({ length: tries }, () => normal() * spread);
  drawn++;
  if (Math.max(...batch) > ratios[winner]) beaten++;
  drawLuck(true);
  $("tally").textContent = `With ${tries} ${tries === 1 ? "try" : "tries"}, luck has beaten my winner in ${beaten} of ${drawn} ${drawn === 1 ? "batch" : "batches"}.`;
}
choices($("tries"), "tries", [[1, "1"], [10, "10"], [50, "50"], [256, "256"]], 256, value => { tries = value; drawn = beaten = 0; draw(); });
$("draw").addEventListener("click", draw);
$("overlap").textContent = `The formal version of this test is the deflated Sharpe ratio. My 256 strategies often hold the same ETFs, so they amount to about ${Math.round(tests.independent_trials)} independent tries. Counting only those raises the score to ${num(tests.deflated_sharpe_independent_trials)}, which still fails.`;

// Test 2. The same calculation as ranks_on_other_half in trial.py, from each block's sums.
const N = blocks.days.length;
function ratiosOn(inside, side) {
  const days = blocks.days.reduce((a, d, b) => a + (inside[b] === side ? d : 0), 0);
  return ratios.map((_, i) => {
    let sum = 0, square = 0;
    for (let b = 0; b < N; b++) if (inside[b] === side) { sum += blocks.sums[b][i]; square += blocks.squares[b][i]; }
    const mean = sum / days;
    return mean / Math.sqrt(square / days - mean * mean);
  });
}
function rankAfter(inside) {
  const first = ratiosOn(inside, true), second = ratiosOn(inside, false);
  const pick = first.indexOf(Math.max(...first));
  return second.filter(r => r >= second[pick]).length; // 1 is the best of 256
}
let inside, place;
function drawRanks() {
  const holder = $("ranks"), height = 250, base = height - 46, bins = DATA.rank_groups;
  const splits = bins.reduce((a, b) => a + b), group = variants.length / bins.length; // each bar covers `group` ranks
  const allSplits = `over all ${splits.toLocaleString("en-GB")} splits`;
  const { svg, width, add } = canvas(holder, height, `Where the chosen strategy ranked on the other half, ${allSplits}. It landed in the bottom half ${(tests.overfitting_probability * 100).toFixed(0)}% of the time.`);
  const slot = width / bins.length, y = c => (base - 48) * c / Math.max(...bins), mine = Math.floor((place - 1) / group);
  bins.forEach((c, i) => {
    const bar = add("rect", { x: i * slot + 1, width: slot - 2, y: base - y(c), height: y(c), fill: i === mine ? BLUE : PALE });
    const zone = add("rect", { x: i * slot, width: slot, y: 0, height: base, fill: "transparent" });
    zone.addEventListener("pointermove", e => { bar.style.opacity = 0.7; showTip(e, `${(c / splits * 100).toFixed(1)}% of splits\nRank ${i * group + 1} to ${(i + 1) * group}`); });
    zone.addEventListener("pointerleave", () => { bar.style.opacity = 1; hideTip(); });
  });
  add("line", { x1: 0, x2: width, y1: base, y2: base, stroke: "#b4bdc9" });
  add("line", { x1: width / 2, x2: width / 2, y1: 0, y2: base, stroke: "#5c6470", "pointer-events": "none" });
  const share = tests.overfitting_probability * 100;
  add("text", { x: width / 2 - 10, y: 14, "text-anchor": "end" }, `Top half: ${(100 - share).toFixed(0)}%`);
  add("text", { x: width / 2 + 10, y: 14 }, `Bottom half: ${share.toFixed(0)}%`);
  add("text", { class: "tick", x: 0, y: base + 20 }, "1st");
  add("text", { class: "tick", x: width, y: base + 20, "text-anchor": "end" }, "256th");
  add("text", { class: "tick", x: width / 2, y: base + 38, "text-anchor": "middle" }, `Rank on the other half, ${allSplits}`);
}
function shuffle() {
  const shuffled = Array.from({ length: N }, (_, b) => b).map(b => [Math.random(), b]).sort((a, b) => a[0] - b[0]).map(p => p[1]);
  inside = Array(N).fill(false);
  shuffled.slice(0, N / 2).forEach(b => { inside[b] = true; });
  place = rankAfter(inside);
  const strip = inside.map(on => Object.assign(document.createElement("span"), { className: on ? "on" : "" }));
  const ends = ["2008", "2019"].map(t => Object.assign(document.createElement("small"), { textContent: t }));
  $("blocks").replaceChildren(...strip, ...ends);
  $("split").textContent = `The best strategy on the blue blocks ranked ${place} of 256 on the grey ones.`;
  drawRanks();
}
$("shuffle").addEventListener("click", shuffle);

// Test 3.
function drawLocked() {
  const from = growth[0].length - 1; // December 2019
  const rebased = values => values.slice(from).map(v => v / values[from] * 1000);
  const lines = [{ name: "Winner", values: rebased(DATA.selected_growth), colour: BLUE }, { name: "Equal weight", values: rebased(DATA.benchmark_growth), colour: EVEN }];
  legend($("legend2"), lines);
  lineChart($("lockedchart"), lines, { label: `Growth of $1 from January 2020 to December 2026: the winner reached ${dollars(lines[0].values.at(-1))}, equal weight ${dollars(lines[1].values.at(-1))}.`, top: Math.ceil(Math.max(...lines.flatMap(l => l.values)) / 250) * 250, step: 250, from });
}
rows($("both"), MEASURES.map(([name, key, format]) => [name, ...[development, locked].flatMap(r => [format(r.selected[key]), format(r.benchmark[key])])]));
const [from, to] = locked.information_ratio_95_interval;
$("interval").textContent = `Seven years is short. The 95% interval for the winner’s information ratio runs from ${num(from)} to ${num(to)}, so the result means “not shown”, not “proven useless”.`;
const later = locked.information_ratio_by_cost;
rows($("costs"), Object.entries(development.selected_information_ratio_by_cost).map(([cost, ratio]) => [cost === "0.10%" ? "0.10% (the rule)" : cost, minus(ratio.toFixed(3)), minus(later[cost].toFixed(3))]));
const byCost = Object.values(development.luck_tests_by_cost);
const luckAlwaysFails = byCost.every(t => t.deflated_sharpe < DATA.pass_marks.deflated_sharpe && t.overfitting_probability >= DATA.pass_marks.overfitting_probability);
$("costnote").textContent = "Trading for 0.05% or less would have put the winner just above zero after 2020." + (luckAlwaysFails ? " Tests 1 and 2 still fail at all five costs, even when each cost picks its own winner." : "");

const result = (id, passed, text) => {
  const icon = node("svg", { width: 22, height: 22, viewBox: "0 0 22 22", "aria-hidden": true });
  icon.append(node("circle", { cx: 11, cy: 11, r: 11, fill: passed ? "#006c10" : "#c22f30" }), node("path", { d: passed ? "M6 11.5l3.4 3.4L16 8" : "M7 7l8 8M15 7l-8 8", stroke: "#fff", "stroke-width": 2.2, fill: "none", "stroke-linecap": "round" }));
  $(id).replaceChildren(icon, `${passed ? "Passed" : "Failed"}. ${text}`);
};
const marks = DATA.pass_marks;
result("result1", tests.deflated_sharpe >= marks.deflated_sharpe, `Deflated Sharpe ratio of ${num(tests.deflated_sharpe)}, and it needed at least ${marks.deflated_sharpe}.`);
result("result2", tests.overfitting_probability < marks.overfitting_probability, `Picking the best backfired in ${(tests.overfitting_probability * 100).toFixed(0)}% of splits, and it needed under ${marks.overfitting_probability * 100}%.`);
result("result3", locked.information_ratio > 0, `Information ratio of ${num(locked.information_ratio)}, and it needed to be above zero.`);

// The live record is read from the repository, so it is current without republishing this page.
async function loadRecord() {
  try {
    const response = await fetch("https://raw.githubusercontent.com/haykalrubiarto/momentum-on-trial/main/forward/returns.csv");
    if (!response.ok) throw new Error(response.status);
    const days = (await response.text()).trim().split("\n").slice(1).map(line => line.split(","));
    if (!days.length) return "Nothing recorded yet. The first trading day is 28 December 2026.";
    const total = column => pct(days.reduce((g, d) => g * (1 + Number(d[column])), 1) - 1);
    return `After ${days.length} trading ${days.length === 1 ? "day" : "days"}, to ${days.at(-1)[0]}: winner ${total(1)}, equal weight ${total(2)}.`;
  } catch {
    return "The record couldn’t be loaded here. The link below always has the latest.";
  }
}
loadRecord().then(text => { $("record").textContent = text; });

function drawAll() { drawField(); drawStrategy(); drawLocked(); drawLuck(false); drawRanks(); }
draw();
shuffle();
drawAll();
let lastWidth = innerWidth;
addEventListener("resize", () => { if (innerWidth !== lastWidth) { lastWidth = innerWidth; drawAll(); } });
