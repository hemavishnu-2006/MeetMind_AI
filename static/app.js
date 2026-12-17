const $ = s => document.querySelector(s);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const say = t => $("#msg").textContent = t;
async function api(url, opts = {}) {
  if (opts.json) { opts.body = JSON.stringify(opts.json); opts.headers = {"Content-Type": "application/json"}; }
  const r = await fetch(url, opts), d = await r.json();
  if (!r.ok) { say(d.error); throw new Error(d.error); }
  return d;
}
const item = (title, text, level = "") => `<div class="item ${esc(level)}"><b>${esc(title)}</b><div>${esc(text)}</div></div>`;
const alerts = list => list.map(g => item(`${g.level}: ${g.title}`, g.detail, g.level)).join("") || "<p>No open gaps.</p>";
async function meta() {
  const m = await api("/api/meta");
  document.querySelectorAll(".meetings").forEach(s => s.innerHTML = m.meetings.map(x => `<option value="${x.id}">${esc(x.date)} ${esc(x.title)}</option>`).join(""));
  document.querySelectorAll(".people").forEach(s => { if (s.options.length < 2) s.insertAdjacentHTML("beforeend", m.employees.map(e => `<option value="${e.id}">${esc(e.name)}</option>`).join("")); });
  return m;
}
async function answer(url, opts, button) {
  const box = $("#answer"); box.hidden = false; box.textContent = "Working..."; button.disabled = true;
  try { const d = await api(url, opts); box.textContent = `${d.mode === "ai" ? "AI answer" : "Demo answer"}\n\n${d.answer}`; }
  catch (e) { box.textContent = e.message; }
  button.disabled = false;
}
const pages = {
  async dashboard() {
    const d = await api("/api/dashboard");
    $("#stats").innerHTML = [[d.health + "%", "Commitments delivered"], [d.total - d.done, "Open"], [d.overdue, "Overdue"], [d.moved, "Deadlines moved"]]
      .map(([n, l]) => `<div><strong>${n}</strong>${l}</div>`).join("");
    $("#thread").innerHTML = d.meetings.map(m => `<div class="stop ${m.status}"><b>${esc(m.title)}</b><div>${m.date}</div>` +
      m.commitments.map(c => `<div class="chip ${c.status === "Done" ? "Done" : c.overdue ? "late" : ""}">${esc(c.task)}<br><b>${esc(c.owner)}</b>, ${c.overdue ? "overdue" : esc(c.status)}${c.slips.length ? `<br>Moved ${c.slips.length} time(s), now ${c.due}` : ""}</div>`).join("") + "</div>").join("");
    $("#alerts").innerHTML = alerts(d.gaps);
  },
  async insights() { $("#alerts").innerHTML = alerts(await api("/api/insights")); },
  async memory() {
    const docs = async () => { const m = await meta(); $("#docs").innerHTML = m.documents.map(d => item(d.filename, "Uploaded " + d.uploaded)).join(""); };
    const find = async () => { const r = await api("/api/search?q=" + encodeURIComponent($("#search").value)); $("#results").innerHTML = r.map(x => item(`${x.kind}: ${x.title}`, x.text)).join("") || "<p>No matches. Try another word.</p>"; };
    $("#search").oninput = find;
    $("#ask").onsubmit = e => { e.preventDefault(); answer("/api/ask", {method: "POST", json: {question: e.target.question.value}}, e.submitter); };
    $("#upload").onsubmit = async e => { e.preventDefault(); const f = e.target;
      const d = await api("/api/upload", {method: "POST", body: new FormData(f)}); say(d.message); f.reset(); await docs(); find(); };
    await docs(); await find();
  },
  async commitments() {
    let all = [], editing;
    const draw = () => {
      const s = $("#fstatus").value, o = $("#fowner").value;
      $("#rows").innerHTML = all.filter(c => (!s || c.status === s) && (!o || c.owner_id == o)).map(c =>
        `<tr><td>${esc(c.task)}${c.slips.map(x => `<br><small>${x.old_due} to ${x.new_due}: ${esc(x.reason)}</small>`).join("")}</td><td>${esc(c.owner)}</td><td>${esc(c.meeting)}</td><td>${c.due}${c.overdue ? " (overdue)" : ""}</td>
        <td><select data-id="${c.id}">${["Pending", "In Progress", "Done"].map(x => `<option ${x === c.status ? "selected" : ""}>${x}</option>`).join("")}</select></td><td><button data-move="${c.id}">Move date</button></td></tr>`).join("");
    };
    const load = async () => { all = await api("/api/commitments"); $("#deps").innerHTML = '<option value="">No dependency</option>' + all.map(c => `<option value="${c.id}">${esc(c.task)}</option>`).join(""); draw(); };
    $("#fstatus").onchange = $("#fowner").onchange = draw;
    $("#rows").onchange = async e => { await api("/api/commitments/" + e.target.dataset.id, {method: "PATCH", json: {status: e.target.value}}); say("Status saved."); load(); };
    $("#rows").onclick = e => { if (e.target.dataset.move) { editing = e.target.dataset.move; $("#move").showModal(); } };
    $("#cancel").onclick = () => $("#move").close();
    $("#moveform").onsubmit = async e => { const f = e.target; await api("/api/commitments/" + editing, {method: "PATCH", json: Object.fromEntries(new FormData(f))}); f.reset(); say("Deadline moved."); load(); };
    $("#add").onsubmit = async e => { e.preventDefault(); const f = e.target; const d = await api("/api/commitments", {method: "POST", json: Object.fromEntries(new FormData(f))}); say(d.message); f.task.value = ""; load(); };
    await meta(); await load();
  },
  async brief() {
    const show = async () => {
      $("#answer").hidden = true;
      const b = await api("/api/brief/" + $("#pick").value);
      const sec = (t, a) => `<h2>${t}</h2>` + (a.join("") || "<p>Nothing recorded.</p>");
      $("#brief").innerHTML = item(b.meeting.title, `${b.meeting.date}. ${b.meeting.notes}`) +
        sec("Attendees", b.attendees.map(p => item(p.name, p.role))) + sec("Suggested agenda", b.agenda.map(a => item(a, ""))) +
        sec("Pending tasks", b.pending.map(c => item(c.task, `${c.owner}, due ${c.due}, ${c.status}`))) +
        sec("Risks", [alerts(b.risks)]) + sec("Previous decisions", b.decisions.map(d => item(d.text, `${d.title}, ${d.date}`)));
    };
    const m = await meta();
    const next = m.meetings.find(x => x.status === "Upcoming"); if (next) $("#pick").value = next.id;
    $("#pick").onchange = show;
    $("#gen").onclick = e => answer(`/api/brief/${$("#pick").value}/summary`, {method: "POST"}, e.target);
    await show();
  }
};
pages[document.body.dataset.page]().catch(e => say(e.message));
