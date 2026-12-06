const labels = {
  draft: "Draft", submitted: "Submitted", interview: "Interview",
  offered: "Offer", accepted: "Accepted", declined: "Declined", rejected: "Rejected",
  awaiting_response: "Awaiting response", interview_pending: "Interview stage",
  offer_pending: "Offer pending",
};
const columns = [
  ["submitted"],
  ["interview", "awaiting_response"],
  ["offered", "interview_pending"],
  ["accepted", "declined", "offer_pending", "rejected"],
];
const colors = {
  submitted: "#387a68", interview: "#527fab", offered: "#427f90",
  accepted: "#327e55", declined: "#a27456", rejected: "#a34f46",
  awaiting_response: "#8a9b94", interview_pending: "#6687a4", offer_pending: "#5e8b90",
};
const byId = (id) => document.getElementById(id);
const addDialog = byId("add-dialog");
const updateDialog = byId("update-dialog");
const updateForm = byId("update-form");
let tracker;

function svgElement(tag, attributes, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text) element.textContent = text;
  return element;
}

function drawFlow(flows, total) {
  const container = byId("flow");
  container.replaceChildren();
  byId("flow-empty").hidden = flows.length !== 0;
  if (!flows.length) return;

  const width = 1010;
  const scale = Math.min(42, 140 / total);
  const gap = 33;
  const nodes = new Map();
  for (const { source, target, count } of flows) {
    for (const key of [source, target]) {
      if (!nodes.has(key)) nodes.set(key, { incoming: 0, outgoing: 0, inOffset: 0, outOffset: 0 });
    }
    nodes.get(source).outgoing += count;
    nodes.get(target).incoming += count;
  }
  const visibleColumns = columns.map((column) => column.filter((key) => nodes.has(key)));
  const columnHeight = (column) => column.reduce(
    (height, key) => height + Math.max(nodes.get(key).incoming, nodes.get(key).outgoing) * scale + gap,
    0,
  );
  const height = Math.max(150, ...visibleColumns.map(columnHeight)) + 25;
  visibleColumns.forEach((column, index) => {
    let y = (height - columnHeight(column) + gap) / 2;
    for (const key of column) {
      const node = nodes.get(key);
      node.count = Math.max(node.incoming, node.outgoing);
      node.x = 5 + index * 276;
      node.y = y;
      y += node.count * scale + gap;
    }
  });

  const svg = svgElement("svg", {
    viewBox: `0 0 ${width} ${height}`, role: "img", "aria-labelledby": "flow-description",
    preserveAspectRatio: "xMinYMid meet",
  });
  svg.append(svgElement("title", { id: "flow-description" }, flows.map(
    ({ source, target, count }) => `${labels[source]} to ${labels[target]}: ${count}`,
  ).join(". ")));
  const sorted = [...flows].sort((a, b) =>
    nodes.get(a.source).y - nodes.get(b.source).y || nodes.get(a.target).y - nodes.get(b.target).y
  );
  for (const { source, target, count } of sorted) {
    const from = nodes.get(source);
    const to = nodes.get(target);
    const thickness = count * scale;
    const x1 = from.x + 10;
    const x2 = to.x;
    const start = from.y + from.outOffset + thickness / 2;
    const end = to.y + to.inOffset + thickness / 2;
    const middle = (x1 + x2) / 2;
    from.outOffset += thickness;
    to.inOffset += thickness;
    const path = svgElement("path", {
      d: `M ${x1} ${start} C ${middle} ${start}, ${middle} ${end}, ${x2} ${end}`,
      fill: "none", stroke: colors[target], "stroke-width": thickness, "stroke-opacity": .33,
    });
    path.append(svgElement("title", {}, `${labels[source]} → ${labels[target]}: ${count}`));
    svg.append(path);
  }
  for (const [key, node] of nodes) {
    svg.append(svgElement("rect", {
      x: node.x, y: node.y, width: 10, height: node.count * scale, rx: 2, fill: colors[key],
    }));
    const x = node.x + 17;
    const y = Math.max(13, node.y - 5);
    const labelWidth = (labels[key].length + String(node.count).length) * 7 + 20;
    svg.append(svgElement("rect", { x: x - 3, y: y - 13, width: labelWidth, height: 18, rx: 3, fill: "#fff", opacity: .94 }));
    svg.append(svgElement("text", { x, y, class: "flow-label" }, `${labels[key]} · ${node.count}`));
  }
  container.append(svg);
}

function renderRows() {
  const query = byId("search").value.trim().toLowerCase();
  const rows = byId("rows");
  rows.replaceChildren();
  for (const item of tracker.applications) {
    if (![item.company, item.job_title, item.job_id].some((value) => value.toLowerCase().includes(query))) continue;
    const row = rows.insertRow();
    const company = document.createElement("span");
    company.className = "company";
    company.textContent = item.company;
    const role = document.createElement("span");
    role.className = "role";
    role.textContent = item.job_title;
    row.insertCell().append(company, role);
    row.insertCell().textContent = item.job_id;
    row.insertCell().textContent = { remote: "Remote", hybrid: "Hybrid", "on-site": "On-site" }[item.work_arrangement];
    const badge = document.createElement("span");
    badge.className = "status";
    badge.dataset.value = item.status;
    badge.textContent = labels[item.status];
    row.insertCell().append(badge);
    row.insertCell().textContent = item.submitted_on || "—";
    if (!tracker.demo) {
      const actions = row.insertCell();
      if (tracker.transitions[item.status].length) {
        const button = document.createElement("button");
        button.className = "button";
        button.textContent = "Update";
        button.setAttribute("aria-label", `Update status for ${item.company}`);
        button.addEventListener("click", () => openStatus(item));
        actions.append(button);
      }
    }
  }
  byId("empty").hidden = rows.children.length > 0;
}

async function request(url, options) {
  const response = await fetch(url, options);
  if (response.ok) return response.json();
  const data = await response.json().catch(() => ({}));
  const detail = Array.isArray(data.detail) ? data.detail.map(({ msg }) => msg).join(" ") : data.detail;
  throw new Error(detail || "The tracker could not complete this request.");
}

async function refresh() {
  tracker = await request("/dashboard/data");
  byId("demo-note").hidden = !tracker.demo;
  byId("new-button").hidden = tracker.demo;
  byId("actions-column").hidden = tracker.demo;
  for (const [key, count] of Object.entries(tracker.counts)) byId(key).textContent = count;
  drawFlow(tracker.flows, tracker.counts.submitted);
  renderRows();
}

function toggleDate() {
  const required = updateForm.elements.status.value === "submitted";
  byId("date-field").hidden = !required;
  updateForm.elements.confirmation_date.required = required;
}

function openStatus(item) {
  updateForm.reset();
  updateForm.dataset.id = item.id;
  byId("update-company").textContent = item.company;
  updateForm.elements.status.replaceChildren(
    ...tracker.transitions[item.status].map((value) => new Option(labels[value], value))
  );
  updateForm.querySelector(".form-error").textContent = "";
  toggleDate();
  updateDialog.showModal();
}

function bindSave(form, dialog, url, method, success) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = form.querySelector(".form-error");
    const button = form.querySelector('button:not([type="button"])');
    button.disabled = true;
    error.textContent = "";
    try {
      const payload = Object.fromEntries(new FormData(form));
      if (!payload.confirmation_date) delete payload.confirmation_date;
      await request(url(), { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      dialog.close();
      byId("notice").textContent = success;
      await refresh().catch(showLoadError);
    } catch (problem) {
      error.textContent = problem.message;
    } finally {
      button.disabled = false;
    }
  });
  form.querySelector(".cancel").addEventListener("click", () => dialog.close());
}

function showLoadError(error) {
  byId("notice").textContent = error.message;
}

byId("new-button").addEventListener("click", () => {
  const form = byId("add-form");
  form.reset();
  form.querySelector(".form-error").textContent = "";
  addDialog.showModal();
});
byId("search").addEventListener("input", () => { if (tracker) renderRows(); });
updateForm.elements.status.addEventListener("change", toggleDate);
bindSave(byId("add-form"), addDialog, () => "/applications", "POST", "Draft saved.");
bindSave(updateForm, updateDialog, () => `/applications/${updateForm.dataset.id}/status`, "PATCH", "Status updated.");
refresh().catch(showLoadError);
