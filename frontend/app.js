// ---------- Tab switching ----------
document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
  });
});

// ---------- Range slider live labels ----------
const dSlip = document.getElementById("d-slip");
const dSlipVal = document.getElementById("d-slip-val");
dSlip.addEventListener("input", () => dSlipVal.textContent = dSlip.value);

const sSlip = document.getElementById("s-slip");
const sSlipVal = document.getElementById("s-slip-val");
sSlip.addEventListener("input", () => sSlipVal.textContent = sSlip.value);

// ---------- Determinism Test ----------
const determinismForm = document.getElementById("determinism-form");
determinismForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    seed: parseInt(document.getElementById("d-seed").value, 10),
    seeding_mode: document.getElementById("d-mode").value,
    stochastic: document.getElementById("d-stochastic").checked,
    slip_prob: parseFloat(dSlip.value),
    runs: parseInt(document.getElementById("d-runs").value, 10),
    max_steps: parseInt(document.getElementById("d-maxsteps").value, 10),
  };

  const resultsEl = document.getElementById("d-results");
  resultsEl.innerHTML = "<h2>Results</h2><p class='hint'>Running...</p>";

  try {
    const res = await fetch("/api/determinism-test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    renderDeterminismResults(data);
  } catch (err) {
    resultsEl.innerHTML = `<h2>Results</h2><p class="hint" style="color:var(--danger)">Error: ${err}</p>`;
  }
});

function renderDeterminismResults(data) {
  const resultsEl = document.getElementById("d-results");
  const badge = data.all_match
    ? `<span class="badge match">ALL ${data.runs.length} RUNS MATCH</span>`
    : `<span class="badge mismatch">RUNS DIVERGED (${data.unique_hash_count} unique trajectories)</span>`;

  const hashLines = data.runs.map((r, i) => `Run ${i + 1}: ${r.hash}  (reward=${r.total_reward}, steps=${r.steps_taken})`).join("\n");

  resultsEl.innerHTML = `
    <h2>Results</h2>
    <p>${badge}</p>
    <div class="hash-list"><pre>${hashLines}</pre></div>
  `;

  if (data.runs.length) {
    drawTrajectory(data.runs[0].trajectory);
    fillTable(data.runs[0].trajectory);
  }
}

function fillTable(trajectory) {
  const tbody = document.querySelector("#d-table tbody");
  tbody.innerHTML = trajectory.map(step => `
    <tr>
      <td>${step.step}</td>
      <td>(${step.state[0]}, ${step.state[1]})</td>
      <td>${step.chosen_action}</td>
      <td>${step.actual_action}</td>
      <td>${step.slipped ? "yes" : ""}</td>
      <td>${step.reward}</td>
      <td>(${step.next_state[0]}, ${step.next_state[1]})</td>
    </tr>
  `).join("");
}

function drawTrajectory(trajectory) {
  const canvas = document.getElementById("d-canvas");
  const ctx = canvas.getContext("2d");
  const size = 5;
  const cell = canvas.width / size;

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // grid lines
  ctx.strokeStyle = "#2a3550";
  for (let i = 0; i <= size; i++) {
    ctx.beginPath();
    ctx.moveTo(i * cell, 0);
    ctx.lineTo(i * cell, canvas.height);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, i * cell);
    ctx.lineTo(canvas.width, i * cell);
    ctx.stroke();
  }

  const toXY = ([x, y]) => [x * cell + cell / 2, y * cell + cell / 2];

  // goal marker
  ctx.fillStyle = "rgba(53,214,138,0.35)";
  ctx.fillRect((size - 1) * cell, (size - 1) * cell, cell, cell);

  // start marker
  ctx.fillStyle = "rgba(91,140,255,0.35)";
  ctx.fillRect(0, 0, cell, cell);

  // path
  ctx.strokeStyle = "#5b8cff";
  ctx.lineWidth = 3;
  ctx.beginPath();
  let [sx, sy] = toXY(trajectory[0].state);
  ctx.moveTo(sx, sy);
  trajectory.forEach(step => {
    const [nx, ny] = toXY(step.next_state);
    ctx.lineTo(nx, ny);
  });
  ctx.stroke();

  // agent dots
  ctx.fillStyle = "#e6ebf5";
  trajectory.forEach(step => {
    const [nx, ny] = toXY(step.next_state);
    ctx.beginPath();
    ctx.arc(nx, ny, 3, 0, Math.PI * 2);
    ctx.fill();
  });
}

// ---------- Seed Sweep ----------
const sweepForm = document.getElementById("sweep-form");
sweepForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const seeds = document.getElementById("s-seeds").value
    .split(",").map(s => parseInt(s.trim(), 10)).filter(n => !Number.isNaN(n));

  const payload = {
    seeds,
    stochastic: document.getElementById("s-stochastic").checked,
    slip_prob: parseFloat(sSlip.value),
    max_steps: parseInt(document.getElementById("s-maxsteps").value, 10),
  };

  const barsEl = document.getElementById("s-bars");
  barsEl.innerHTML = "<p class='hint'>Running...</p>";

  try {
    const res = await fetch("/api/seed-sweep", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    renderSweepResults(data);
  } catch (err) {
    barsEl.innerHTML = `<p class="hint" style="color:var(--danger)">Error: ${err}</p>`;
  }
});

function renderSweepResults(data) {
  const barsEl = document.getElementById("s-bars");
  const maxAbs = Math.max(1, ...data.results.map(r => Math.abs(r.total_reward)));

  barsEl.innerHTML = data.results.map(r => {
    const pct = Math.max(4, Math.round((Math.abs(r.total_reward) / maxAbs) * 100));
    const goalTag = r.reached_goal ? "reached goal" : "did not reach goal";
    return `
      <div class="bar-row">
        <div class="label">seed ${r.seed_requested}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        <div class="value">${r.total_reward.toFixed(0)}</div>
      </div>
      <div class="hint" style="margin:-4px 0 8px 82px;">${goalTag} in ${r.steps_taken} steps &middot; hash ${r.hash}</div>
    `;
  }).join("");
}
