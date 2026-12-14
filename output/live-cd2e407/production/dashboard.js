const get = id => document.getElementById(id);
const filters = ["scope", "stage", "worker"];
const format = new Intl.NumberFormat("en-AU", { maximumFractionDigits: 3 });
const time = new Intl.DateTimeFormat("en-AU", {
  dateStyle: "medium", timeStyle: "medium", timeZone: "Australia/Brisbane"
});

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function eventCard(event) {
  const card = element("article", null, "entry");
  const row = element("div", null, "row");
  const date = event.start ? time.format(new Date(event.start)) : event.date;
  const warning = ["Failed", "Blocked"].includes(event.status);
  row.append(element("span", [date, event.worker, event.scope, event.stage].join(" · "), "meta"),
    element("span", event.status, warning ? "status warn" : "status"));
  card.append(row, element("h3", event.title), element("p", event.evidence));
  const units = { elapsed:"s elapsed", compute:"s processing", labour:"s human work",
    triangles:"triangles", bytes:"bytes", aud:"AUD", usd:"USD" };
  const metrics = Object.keys(units).filter(key => event[key] != null)
    .map(key => format.format(event[key]) + " " + units[key]);
  if (metrics.length) card.append(element("div", metrics.join("  ·  "), "meta"));
  return card;
}

function total(events, key, suffix) {
  const known = events.map(event => event[key]).filter(Number.isFinite);
  if (!known.length) return "—";
  return format.format(known.reduce((sum, value) => sum + value, 0)) + suffix;
}

function render(data) {
  get("stamp").textContent = "Snapshot · " + time.format(new Date(data.updated)) + " AEST";
  for (const [topic, choice, reason] of data.decisions) {
    const item = element("details");
    const title = element("summary");
    title.append(element("small", topic), document.createTextNode(choice));
    item.append(title, element("p", reason));
    get("choices").append(item);
  }
  const events = data.events.slice().reverse();
  const trials = {"shape-512":"Shape only", "texture-512-atlas-1024":"Texture and simplify",
    "texture-512-atlas-1024-reseed":"Repeat with new seeds"};
  for (const trial of data.trials) {
    const row = get("bench").insertRow();
    for (const value of [trials[trial.stage] || trial.stage, trial.seconds + " s", format.format(trial.triangles),
      (trial.size / 1000000).toFixed(2) + " MB", format.format(trial.peak) + " MiB"]) row.insertCell().textContent = value;
  }
  for (const field of ["worker", "stage"]) {
    const options = field === "stage" ? data.stages : [...new Set(events.map(e => e.worker))].sort();
    for (const option of options) get(field).add(new Option(option, option));
  }
  function update() {
    const selected = events.filter(event => filters.every(field =>
      !get(field).value || event[field] === get(field).value));
    get("summary").textContent = selected.length + " of " + events.length + " entries";
    get("events").replaceChildren(...selected.map(eventCard));
    if (!selected.length) get("events").append(element("p", "No entries match these filters."));
    const table = get("metrics");
    table.replaceChildren();
    for (const stage of [...data.stages, "All selected"]) {
      const rows = stage === "All selected" ? selected : selected.filter(e => e.stage === stage);
      const tr = table.insertRow();
      for (const value of [stage, rows.length, total(rows,"compute"," s"), total(rows,"labour"," s"),
        total(rows,"aud",""), total(rows,"usd","")]) tr.insertCell().textContent = value;
    }
  }
  for (const id of filters) get(id).addEventListener("change", update);
  update();
}

if (window.snapshot) {
  const link = document.querySelector("a[download]");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(window.snapshot, null, 2)], {type:"application/json"}));
  link.download = "record.json";
  render(window.snapshot);
} else {
  fetch("record.json", { cache:"no-store" })
  .then(response => {
    if (!response.ok) throw new Error("Record unavailable");
    return response.json();
  })
  .then(render)
  .catch(() => { get("stamp").textContent = "Could not load the production record. Refresh to retry."; });
}
