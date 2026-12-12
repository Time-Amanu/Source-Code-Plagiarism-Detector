const state = {
  selectedPairId: null,
  mode: "raw",
  layout: "split",
  sortBy: "similarity",
  order: "desc",
  minSim: 0,
  query: "",
  currentDetail: null,
};

const els = {
  kpiSubs: document.getElementById("kpi-subs"),
  kpiHigh: document.getElementById("kpi-high"),
  kpiAvg: document.getElementById("kpi-avg"),
  kpiTime: document.getElementById("kpi-time"),
  pairList: document.getElementById("pair-list"),
  searchInput: document.getElementById("search-input"),
  hitBadge: document.getElementById("exact-hit-badge"),
  sortSelect: document.getElementById("sort-select"),
  riskFilters: document.getElementById("risk-filters"),
  inspectorEmpty: document.getElementById("inspector-empty"),
  inspectorContent: document.getElementById("inspector-content"),
  detailTitle: document.getElementById("detail-title"),
  detailSubtitle: document.getElementById("detail-subtitle"),
  detailScoreBadge: document.getElementById("detail-score-badge"),
  mKgram: document.getElementById("m-kgram"),
  mStruct: document.getElementById("m-struct"),
  mLines: document.getElementById("m-lines"),
  mDiffStats: document.getElementById("m-diff-stats"),
  layoutSplit: document.getElementById("layout-split"),
  layoutUnified: document.getElementById("layout-unified"),
  modeRaw: document.getElementById("mode-raw"),
  modeNorm: document.getElementById("mode-norm"),
  btnUndo: document.getElementById("btn-undo"),
  btnRedo: document.getElementById("btn-redo"),
  btnEditSnap: document.getElementById("btn-edit-snap"),
  timelinePills: document.getElementById("timeline-pills"),
  editorDrawer: document.getElementById("editor-drawer"),
  snapLabel: document.getElementById("snap-label"),
  editLeftLabel: document.getElementById("edit-left-label"),
  editRightLabel: document.getElementById("edit-right-label"),
  editLeftCode: document.getElementById("edit-left-code"),
  editRightCode: document.getElementById("edit-right-code"),
  btnSaveSnap: document.getElementById("btn-save-snap"),
  btnCancelEdit: document.getElementById("btn-cancel-edit"),
  diffColHeaders: document.getElementById("diff-col-headers"),
  diffLeftHeader: document.getElementById("diff-left-header"),
  diffRightHeader: document.getElementById("diff-right-header"),
  diffRows: document.getElementById("diff-rows"),
  modalOverlay: document.getElementById("modal-overlay"),
  btnAddSub: document.getElementById("btn-add-sub"),
  btnCloseModal: document.getElementById("btn-close-modal"),
  btnCancelModal: document.getElementById("btn-cancel-modal"),
  addSubForm: document.getElementById("add-sub-form"),
  btnReset: document.getElementById("btn-reset"),
  btnTheme: document.getElementById("btn-theme"),
  iconSun: document.getElementById("icon-sun"),
  iconMoon: document.getElementById("icon-moon"),
};

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function riskColor(risk) {
  if (risk === "high") return "var(--high)";
  if (risk === "medium") return "var(--med)";
  return "var(--low)";
}

async function fetchReports() {
  const params = new URLSearchParams({
    sort_by: state.sortBy,
    order: state.order,
    q: state.query,
    min_sim: String(state.minSim),
  });
  const res = await fetch(`/api/reports?${params.toString()}`);
  const data = await res.json();

  els.kpiSubs.textContent = data.summary.total_submissions;
  els.kpiHigh.textContent = data.summary.high_risk_pairs;
  els.kpiAvg.textContent = `${data.summary.avg_similarity}%`;
  els.kpiTime.textContent = `${data.summary.scan_time_ms} ms`;

  els.hitBadge.classList.toggle("hidden", !data.summary.exact_match);
  renderPairList(data.reports);

  if (!state.selectedPairId && data.reports.length > 0) {
    selectPair(data.reports[0].pair_id);
  }
}

function renderPairList(reports) {
  if (reports.length === 0) {
    els.pairList.innerHTML = `<div class="empty-state" style="padding:36px 12px;"><p class="empty-desc">No matching pairs found.</p></div>`;
    return;
  }

  els.pairList.innerHTML = reports
    .map((r) => {
      const active = r.pair_id === state.selectedPairId ? "active" : "";
      const color = riskColor(r.risk);
      return `
        <div class="pair-item ${active}" data-pair-id="${escapeHtml(r.pair_id)}">
          <div class="pair-row-1">
            <span class="pair-authors">${escapeHtml(r.left_author)} &amp; ${escapeHtml(r.right_author)}</span>
            <span class="match-badge">
              <span class="dot dot-${r.risk}"></span>
              ${r.similarity_pct}%
            </span>
          </div>
          <div class="pair-files">${escapeHtml(r.left_file)} &harr; ${escapeHtml(r.right_file)}</div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${r.similarity_pct}%; background:${color};"></div>
          </div>
          <div class="pair-foot">
            <span>${r.overlapping_lines} shared lines</span>
            <span>${escapeHtml(r.latest_timestamp)}</span>
          </div>
        </div>
      `;
    })
    .join("");

  els.pairList.querySelectorAll(".pair-item").forEach((card) => {
    card.addEventListener("click", () => selectPair(card.dataset.pairId));
  });
}

async function selectPair(pairId) {
  state.selectedPairId = pairId;
  els.pairList.querySelectorAll(".pair-item").forEach((c) => {
    c.classList.toggle("active", c.dataset.pairId === pairId);
  });
  await loadPairDetail();
}

async function loadPairDetail() {
  if (!state.selectedPairId) return;
  const params = new URLSearchParams({
    pair_id: state.selectedPairId,
    mode: state.mode,
  });
  const res = await fetch(`/api/pair?${params.toString()}`);
  if (!res.ok) return;
  const detail = await res.json();
  state.currentDetail = detail;
  renderPairDetail(detail);
}

function renderDiffRows(d) {
  els.diffColHeaders.classList.toggle("hidden", state.layout === "unified");

  if (state.layout === "unified") {
    const unifiedHtml = [];
    for (const row of d.diff.rows) {
      if (row.type === "equal") {
        unifiedHtml.push(`
          <div class="diff-row unified type-equal">
            <div class="diff-cell">
              <span class="diff-ln">${row.left_line ?? ""}</span>
              <span class="diff-ln">${row.right_line ?? ""}</span>
              <span class="diff-mark"> </span>
              <span class="diff-code">${escapeHtml(row.left_text)}</span>
            </div>
          </div>
        `);
      } else if (row.type === "delete" || row.type === "replace") {
        unifiedHtml.push(`
          <div class="diff-row unified type-delete">
            <div class="diff-cell">
              <span class="diff-ln">${row.left_line ?? ""}</span>
              <span class="diff-ln"></span>
              <span class="diff-mark">-</span>
              <span class="diff-code">${escapeHtml(row.left_text)}</span>
            </div>
          </div>
        `);
        if (row.type === "replace") {
          unifiedHtml.push(`
            <div class="diff-row unified type-insert">
              <div class="diff-cell">
                <span class="diff-ln"></span>
                <span class="diff-ln">${row.right_line ?? ""}</span>
                <span class="diff-mark">+</span>
                <span class="diff-code">${escapeHtml(row.right_text)}</span>
              </div>
            </div>
          `);
        }
      } else if (row.type === "insert") {
        unifiedHtml.push(`
          <div class="diff-row unified type-insert">
            <div class="diff-cell">
              <span class="diff-ln"></span>
              <span class="diff-ln">${row.right_line ?? ""}</span>
              <span class="diff-mark">+</span>
              <span class="diff-code">${escapeHtml(row.right_text)}</span>
            </div>
          </div>
        `);
      }
    }
    els.diffRows.innerHTML = unifiedHtml.join("");
    return;
  }

  els.diffRows.innerHTML = d.diff.rows
    .map((row) => {
      let leftMark = " ";
      let rightMark = " ";
      if (row.type === "delete") leftMark = "-";
      if (row.type === "insert") rightMark = "+";
      if (row.type === "replace") {
        leftMark = "~";
        rightMark = "~";
      }
      return `
        <div class="diff-row type-${row.type}">
          <div class="diff-cell diff-left">
            <span class="diff-ln">${row.left_line ?? ""}</span>
            <span class="diff-mark">${leftMark}</span>
            <span class="diff-code">${escapeHtml(row.left_text)}</span>
          </div>
          <div class="diff-cell diff-right">
            <span class="diff-ln">${row.right_line ?? ""}</span>
            <span class="diff-mark">${rightMark}</span>
            <span class="diff-code">${escapeHtml(row.right_text)}</span>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderPairDetail(d) {
  els.inspectorEmpty.classList.add("hidden");
  els.inspectorContent.classList.remove("hidden");

  els.detailTitle.textContent = `${d.left_author} vs ${d.right_author}`;
  els.detailSubtitle.textContent = `${d.left_file} ↔ ${d.right_file} · ${d.mode === "normalized" ? "Normalized Canonical Tokens" : "Raw Source"}`;
  els.detailScoreBadge.textContent = `${d.metrics.similarity_pct}% Match`;

  els.mKgram.textContent = `${d.metrics.kgram_pct}%`;
  els.mStruct.textContent = `${d.metrics.structural_pct}%`;
  els.mLines.textContent = `${d.metrics.overlapping_lines}`;
  const st = d.diff.stats;
  els.mDiffStats.textContent = `${st.equal}= / ${st.insert}+ / ${st.delete}- / ${st.replace}~`;

  els.diffLeftHeader.textContent = `${d.left_author} · ${d.left_file}`;
  els.diffRightHeader.textContent = `${d.right_author} · ${d.right_file}`;

  const h = d.history;
  els.btnUndo.disabled = !h.can_undo;
  els.btnRedo.disabled = !h.can_redo;
  els.timelinePills.innerHTML = h.timeline
    .map((snap, idx) => {
      const isCur = idx === h.timeline.length - 1 ? "current" : "";
      return `<span class="timeline-pill ${isCur}">v${snap.version_id} · ${escapeHtml(snap.label)} (${snap.similarity_pct}%)</span>`;
    })
    .join("");

  renderDiffRows(d);
}

// Theme toggle
els.btnTheme.addEventListener("click", () => {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  els.iconSun.classList.toggle("hidden", next === "dark");
  els.iconMoon.classList.toggle("hidden", next === "light");
});

// Controls
els.searchInput.addEventListener("input", (e) => {
  state.query = e.target.value;
  fetchReports();
});

els.sortSelect.addEventListener("change", (e) => {
  const [sortBy, order] = e.target.value.split(":");
  state.sortBy = sortBy;
  state.order = order;
  fetchReports();
});

els.riskFilters.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    els.riskFilters.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.minSim = Number(btn.dataset.min || 0);
    fetchReports();
  });
});

[els.layoutSplit, els.layoutUnified].forEach((btn) => {
  btn.addEventListener("click", () => {
    state.layout = btn.dataset.layout;
    els.layoutSplit.classList.toggle("active", state.layout === "split");
    els.layoutUnified.classList.toggle("active", state.layout === "unified");
    if (state.currentDetail) renderDiffRows(state.currentDetail);
  });
});

[els.modeRaw, els.modeNorm].forEach((btn) => {
  btn.addEventListener("click", () => {
    state.mode = btn.dataset.mode;
    els.modeRaw.classList.toggle("active", state.mode === "raw");
    els.modeNorm.classList.toggle("active", state.mode === "normalized");
    loadPairDetail();
  });
});

els.btnUndo.addEventListener("click", async () => {
  if (!state.selectedPairId) return;
  const res = await fetch("/api/revision/step", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pair_id: state.selectedPairId, direction: "undo", mode: state.mode }),
  });
  if (res.ok) {
    const detail = await res.json();
    state.currentDetail = detail;
    renderPairDetail(detail);
  }
});

els.btnRedo.addEventListener("click", async () => {
  if (!state.selectedPairId) return;
  const res = await fetch("/api/revision/step", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pair_id: state.selectedPairId, direction: "redo", mode: state.mode }),
  });
  if (res.ok) {
    const detail = await res.json();
    state.currentDetail = detail;
    renderPairDetail(detail);
  }
});

els.btnEditSnap.addEventListener("click", () => {
  if (!state.currentDetail) return;
  els.editLeftLabel.textContent = `${state.currentDetail.left_author} (${state.currentDetail.left_file})`;
  els.editRightLabel.textContent = `${state.currentDetail.right_author} (${state.currentDetail.right_file})`;
  els.editLeftCode.value = state.currentDetail.left_code;
  els.editRightCode.value = state.currentDetail.right_code;
  els.editorDrawer.classList.remove("hidden");
});

els.btnCancelEdit.addEventListener("click", () => {
  els.editorDrawer.classList.add("hidden");
});

els.btnSaveSnap.addEventListener("click", async () => {
  if (!state.selectedPairId) return;
  const res = await fetch("/api/revision/push", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      pair_id: state.selectedPairId,
      label: els.snapLabel.value.trim() || "Manual Edit",
      left_code: els.editLeftCode.value,
      right_code: els.editRightCode.value,
    }),
  });
  if (res.ok) {
    els.editorDrawer.classList.add("hidden");
    const detail = await res.json();
    state.currentDetail = detail;
    renderPairDetail(detail);
  }
});

// Modal
els.btnAddSub.addEventListener("click", () => els.modalOverlay.classList.remove("hidden"));
els.btnCloseModal.addEventListener("click", () => els.modalOverlay.classList.add("hidden"));
els.btnCancelModal.addEventListener("click", () => els.modalOverlay.classList.add("hidden"));

els.addSubForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    author: document.getElementById("sub-author").value,
    filename: document.getElementById("sub-file").value,
    language: document.getElementById("sub-lang").value,
    code: document.getElementById("sub-code").value,
  };
  const res = await fetch("/api/submissions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.ok) {
    els.modalOverlay.classList.add("hidden");
    els.addSubForm.reset();
    state.selectedPairId = null;
    await fetchReports();
  }
});

els.btnReset.addEventListener("click", async () => {
  await fetch("/api/reset", { method: "POST" });
  state.selectedPairId = null;
  els.editorDrawer.classList.add("hidden");
  await fetchReports();
});

fetchReports();
