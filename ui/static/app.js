/* ba7es UI — streaming workflow client, rendering, and session history */

const STAGES = [
  { key: "scoping_node", title: "Scoping", desc: "Understand the request and check scope" },
  { key: "clarification_node", title: "Clarification", desc: "Add missing context when needed" },
  { key: "planning_node", title: "Planning", desc: "Break the topic into research questions" },
  { key: "research_execution", title: "Search & extraction", desc: "Run quick or deep web research" },
  { key: "evidence_processing", title: "Evidence processing", desc: "Split sources into traceable passages" },
  { key: "evidence_analysis", title: "Evidence analysis", desc: "Extract findings, conflicts, and gaps" },
  { key: "research_synthesis", title: "Synthesis", desc: "Combine analyses into one answer" },
  { key: "report_writing", title: "Report writing", desc: "Draft and assemble the cited report" },
];

const STAGE_KEYS = STAGES.map((stage) => stage.key);

const TABS = [
  { key: "report", label: "Report" },
  { key: "synthesis", label: "Synthesis" },
  { key: "analysis", label: "Analysis" },
  { key: "evidence", label: "Evidence" },
  { key: "execution", label: "Execution" },
  { key: "plan", label: "Plan" },
];

const THEME_KEY = "ba7es-theme";
const HISTORY_KEY = "ba7es-history";
const MAX_HISTORY = 8;

const state = {
  threadId: null,
  query: "",
  running: false,
  activeTab: null,
  userSelectedTab: false,
  result: {},
  stages: {},
  stepCount: 0,
  clarification: null,
  history: [],
  currentHistoryId: null,
};

const $ = (id) => document.getElementById(id);

const esc = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");

const shortId = (value) => {
  const text = String(value ?? "");
  return text.length > 10 ? `${text.slice(0, 8)}…` : text || "—";
};

const idChip = (value) =>
  `<span class="id-chip" title="${esc(value)}">${esc(shortId(value))}</span>`;

const fmtScore = (value) => {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(2) : "n/a";
};

let RUN_IDLE_HTML = "";
let RESUME_IDLE_HTML = "";
let toastTimer = null;
let toastEl = null;

/* ------------------------------ Theme ------------------------------ */

function initTheme() {
  let saved = null;
  try {
    saved = localStorage.getItem(THEME_KEY);
  } catch {
    saved = null;
  }
  document.documentElement.dataset.theme = saved === "light" ? "light" : "dark";
}

function toggleTheme() {
  const next =
    document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  try {
    localStorage.setItem(THEME_KEY, next);
  } catch {
    /* ignore storage errors */
  }
}

/* ----------------------------- Helpers ----------------------------- */

function showToast(message) {
  if (!toastEl) {
    toastEl = document.createElement("div");
    toastEl.className = "toast";
    document.body.appendChild(toastEl);
  }
  toastEl.textContent = message;
  toastEl.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("visible"), 2200);
}

function setStatus(kind, text) {
  $("statusPill").className = `status-pill ${kind}`;
  $("statusText").textContent = text;
}

function showError(message) {
  const banner = $("errorBanner");
  if (!message) {
    banner.classList.add("hidden");
    $("errorText").textContent = "";
    return;
  }
  $("errorText").textContent = message;
  banner.classList.remove("hidden");
}

function autoResize(element) {
  element.style.height = "auto";
  element.style.height = `${Math.min(element.scrollHeight, 220)}px`;
}

function formatTime(timestamp) {
  try {
    return new Date(timestamp).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

/* ----------------------------- Pipeline ---------------------------- */

function resetStages() {
  state.stages = {};
  for (const stage of STAGES) {
    state.stages[stage.key] = { status: "pending", lines: [] };
  }
  state.stepCount = 0;
}

function markAllStagesDone() {
  for (const stage of STAGES) {
    const current = state.stages[stage.key] || {
      status: "pending",
      lines: [],
    };
    let lines = current.lines || [];
    if (stage.key === "clarification_node" && current.status !== "done") {
      lines = ["No clarification was needed."];
    }
    state.stages[stage.key] = { status: "done", lines };
  }
}

function handleStep(step) {
  state.stepCount += 1;
  const key = step.node;
  state.stages[key] = {
    status: "done",
    lines: step.lines || [],
  };

  for (const otherKey of STAGE_KEYS) {
    if (otherKey !== key && state.stages[otherKey]?.status === "active") {
      state.stages[otherKey].status = "pending";
    }
  }

  let nextKey = null;
  if (key === "scoping_node") {
    const asksClarification = (step.lines || []).some((line) =>
      line.startsWith("Clarification needed:")
    );
    nextKey = asksClarification ? "clarification_node" : "planning_node";
  } else if (key === "clarification_node") {
    nextKey = "scoping_node";
  } else {
    const index = STAGE_KEYS.indexOf(key);
    nextKey = STAGE_KEYS[index + 1] || null;
  }

  if (nextKey && state.stages[nextKey]) {
    state.stages[nextKey].status = "active";
  }
}

function renderPipeline() {
  $("pipeline").innerHTML = STAGES.map((stage, index) => {
    const current = state.stages[stage.key] || {
      status: "pending",
      lines: [],
    };
    const lines = (current.lines || [])
      .map((line) => `<div class="pipeline-line">${esc(line)}</div>`)
      .join("");
    return `
      <li class="pipeline-item ${current.status}">
        <span class="pipeline-index"><span class="step-number">${index + 1}</span></span>
        <div class="pipeline-body">
          <div class="pipeline-node">${esc(stage.title)}</div>
          <div class="pipeline-desc">${esc(stage.desc)}</div>
          ${lines ? `<div class="pipeline-lines">${lines}</div>` : ""}
        </div>
      </li>
    `;
  }).join("");

  const count = state.stepCount;
  $("stepCounter").textContent = `${count} step${count === 1 ? "" : "s"}`;
}

/* --------------------------- Busy / status ------------------------- */

function setStatusRunning(label) {
  state.running = true;
  $("queryInput").disabled = true;
  $("answerInput").disabled = true;
  $("runBtn").disabled = true;
  $("resumeBtn").disabled = true;
  $("runBtn").innerHTML =
    '<span class="btn-spinner"></span><span class="btn-label">Researching...</span>';
  $("resumeBtn").innerHTML =
    '<span class="btn-spinner"></span><span class="btn-label">Continuing...</span>';
  setStatus("running", label);
}

function setStatusIdle() {
  state.running = false;
  $("queryInput").disabled = false;
  $("answerInput").disabled = false;
  $("runBtn").disabled = false;
  $("resumeBtn").disabled = false;
  $("runBtn").innerHTML = RUN_IDLE_HTML;
  $("resumeBtn").innerHTML = RESUME_IDLE_HTML;
}

/* -------------------------- Clarification -------------------------- */

function showClarification(payload) {
  const question = payload?.question || "Please clarify your request.";
  const reason = payload?.verification || "";
  $("clarifyQuestion").textContent = question;
  const reasonEl = $("clarifyReason");
  if (reason) {
    reasonEl.textContent = `Reason: ${reason}`;
    reasonEl.classList.remove("hidden");
  } else {
    reasonEl.textContent = "";
    reasonEl.classList.add("hidden");
  }
  $("answerInput").value = "";
  $("clarificationCard").classList.remove("hidden");
  setTimeout(() => {
    $("clarificationCard").scrollIntoView({ behavior: "smooth", block: "center" });
    $("answerInput").focus();
  }, 80);
}

function hideClarification() {
  $("clarificationCard").classList.add("hidden");
  $("answerInput").value = "";
}

/* ---------------------------- Workspace ---------------------------- */

function showWorkspace() {
  $("workspace").classList.remove("hidden");
  document.body.classList.add("has-session");
}

function resetWorkspace() {
  if (state.running) return;
  state.threadId = null;
  state.query = "";
  state.result = {};
  state.activeTab = null;
  state.userSelectedTab = false;
  state.clarification = null;
  state.currentHistoryId = null;
  resetStages();
  $("queryInput").value = "";
  autoResize($("queryInput"));
  hideClarification();
  showError("");
  $("workspace").classList.add("hidden");
  $("tabs").classList.add("hidden");
  $("tabs").innerHTML = "";
  $("resultsContent").innerHTML = "";
  $("resultActions").innerHTML = "";
  document.body.classList.remove("has-session");
  setStatus("ready", "Ready");
  renderPipeline();
  renderHistory();
  $("queryInput").focus();
}

/* ------------------------ Streaming transport ---------------------- */

async function streamRequest(url, payload, onEvent) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.error) {
        message = data.error;
      } else if (typeof data?.detail === "string") {
        message = data.detail;
      }
    } catch {
      /* ignore parse errors */
    }
    throw new Error(message);
  }

  if (!response.body) {
    const data = await response.json();
    onEvent(data);
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let newlineIndex = buffer.indexOf("\n");
    while (newlineIndex >= 0) {
      const line = buffer.slice(0, newlineIndex).trim();
      buffer = buffer.slice(newlineIndex + 1);
      if (line) onEvent(JSON.parse(line));
      newlineIndex = buffer.indexOf("\n");
    }
  }

  buffer += decoder.decode();
  const tail = buffer.trim();
  if (tail) onEvent(JSON.parse(tail));
}

/* ----------------------------- Run flow ---------------------------- */

function handleStreamEvent(event) {
  if (event.thread_id) state.threadId = event.thread_id;

  if (event.type === "step") {
    handleStep(event.step);
    if (event.partial && Object.keys(event.partial).length) {
      state.result = { ...state.result, ...event.partial };
    }
    renderPipeline();
    renderTabs();
    renderResultsContent();
    return;
  }

  if (event.type === "clarification") {
    state.clarification = event.clarification;
    setStatusIdle();
    setStatus("waiting", "Waiting for clarification");
    state.stages.clarification_node = {
      status: "waiting",
      lines: state.stages.clarification_node?.lines || [],
    };
    renderPipeline();
    showClarification(event.clarification);
    renderTabs();
    renderResultsContent();
    return;
  }

  if (event.type === "complete") {
    state.result = event.result || {};
    state.clarification = null;
    setStatusIdle();
    markAllStagesDone();
    hideClarification();
    setStatus("complete", "Complete");
    renderPipeline();
    renderTabs();
    renderResultsContent();
    saveCurrentSession();
    return;
  }

  if (event.type === "error") {
    handleFailure(new Error(event.error || "Research failed."));
  }
}

function handleFailure(error) {
  setStatusIdle();
  setStatus("error", "Failed");
  for (const key of STAGE_KEYS) {
    const stage = state.stages[key];
    if (stage && (stage.status === "active" || stage.status === "waiting")) {
      stage.status = "error";
    }
  }
  renderPipeline();
  showError(error?.message || "Something went wrong.");
  renderTabs();
  renderResultsContent();
}

async function startRun(query) {
  showError("");
  hideClarification();
  resetStages();
  state.threadId = null;
  state.query = query;
  state.result = {};
  state.activeTab = null;
  state.userSelectedTab = false;
  state.clarification = null;
  state.currentHistoryId = null;

  showWorkspace();
  setStatusRunning("Running research...");
  renderPipeline();
  renderTabs();
  renderResultsContent();
  renderHistory();

  try {
    await streamRequest("/api/run/stream", { query }, handleStreamEvent);
    if (state.running) {
      handleFailure(
        new Error("The stream closed before the research completed.")
      );
    }
  } catch (error) {
    handleFailure(error);
  }
}

async function continueResearch() {
  if (state.running) return;
  const answer = $("answerInput").value.trim();
  if (!answer) {
    showError("Please enter an answer before continuing.");
    $("answerInput").focus();
    return;
  }
  if (!state.threadId) {
    showError("No paused session was found. Start a new research question.");
    return;
  }

  showError("");
  setStatusRunning("Continuing research...");
  try {
    await streamRequest(
      "/api/resume/stream",
      { thread_id: state.threadId, answer },
      handleStreamEvent
    );
    if (state.running) {
      handleFailure(
        new Error("The stream closed before the research completed.")
      );
    }
  } catch (error) {
    handleFailure(error);
  }
}

/* --------------------------- Tabs / output ------------------------- */

function tabCount(key) {
  const data = state.result[key];
  if (!data) return null;
  switch (key) {
    case "report":
      return data.sections?.length ?? null;
    case "synthesis":
      return data.findings?.length ?? null;
    case "analysis":
      return data.question_analyses?.length ?? null;
    case "evidence":
      return (
        data.total_passages ??
        data.question_results?.reduce(
          (sum, item) => sum + (item.passages?.length || 0),
          0
        ) ??
        null
      );
    case "execution":
      return (
        data.total_sources ??
        data.question_results?.reduce(
          (sum, item) => sum + (item.sources?.length || 0),
          0
        ) ??
        null
      );
    case "plan":
      return data.questions?.length ?? null;
    default:
      return null;
  }
}

function renderResultActions() {
  const actions = $("resultActions");
  if (!state.result.report) {
    actions.innerHTML = "";
    return;
  }
  actions.innerHTML = `
    <button type="button" class="ghost-btn" data-action="copy">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <rect x="9" y="9" width="11" height="11" rx="2" />
        <path d="M5 15V5a2 2 0 012-2h10" />
      </svg>
      Copy Markdown
    </button>
    <button type="button" class="ghost-btn" data-action="download">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 3v12M7 10l5 5 5-5M5 21h14" />
      </svg>
      Download .md
    </button>
  `;
}

function renderTabs() {
  const available = TABS.filter((tab) => state.result[tab.key] != null);
  const tabsEl = $("tabs");

  if (!available.length) {
    tabsEl.classList.add("hidden");
    tabsEl.innerHTML = "";
    state.activeTab = null;
  } else {
    tabsEl.classList.remove("hidden");
    const keys = available.map((tab) => tab.key);
    if (!state.userSelectedTab) {
      state.activeTab = keys[0];
    } else if (!keys.includes(state.activeTab)) {
      state.activeTab = keys[0];
    }
    tabsEl.innerHTML = available
      .map((tab) => {
        const count = tabCount(tab.key);
        const badge =
          count === null ? "" : `<span class="tab-badge">${esc(count)}</span>`;
        return `
          <button type="button" class="tab ${tab.key === state.activeTab ? "active" : ""}" data-tab="${tab.key}">
            ${esc(tab.label)}${badge}
          </button>
        `;
      })
      .join("");
  }

  renderResultActions();
}

function renderResultsContent() {
  const container = $("resultsContent");

  if (!state.activeTab || state.result[state.activeTab] == null) {
    if (state.running) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="loading-ring"></div>
          <strong>Research in progress</strong>
          <p>ba7es is working through the workflow. Results will appear here as each stage completes.</p>
          <div class="skeleton-lines">
            <div class="skeleton w-90"></div>
            <div class="skeleton w-80"></div>
            <div class="skeleton w-60"></div>
          </div>
        </div>
      `;
    } else if (state.stages.clarification_node?.status === "waiting") {
      container.innerHTML = `
        <div class="empty-state">
          <strong>Waiting for your clarification</strong>
          <p>Answer the question above and continue to see the research results.</p>
        </div>
      `;
    } else {
      container.innerHTML = `
        <div class="empty-state">
          <strong>No results yet</strong>
          <p>Run a research question to see the report, synthesis, analysis, and evidence here.</p>
        </div>
      `;
    }
    return;
  }

  const renderers = {
    report: renderReport,
    synthesis: renderSynthesis,
    analysis: renderAnalysis,
    evidence: renderEvidence,
    execution: renderExecution,
    plan: renderPlan,
  };
  const renderer = renderers[state.activeTab];
  container.innerHTML = renderer ? renderer(state.result[state.activeTab]) : "";
}

/* --------------------------- Render: report ------------------------ */

function renderRichText(text, referenceCount) {
  const escaped = esc(text);
  const linked = escaped.replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (match, group) => {
    const numbers = group
      .split(",")
      .map((value) => Number(value.trim()));
    const valid = numbers.every(
      (number) =>
        Number.isInteger(number) && number >= 1 && number <= referenceCount
    );
    if (!valid) return match;
    return numbers
      .map(
        (number) =>
          `<a class="citation" href="#ref-${number}">${number}</a>`
      )
      .join("");
  });
  return linked
    .split(/\n\s*\n/)
    .map((paragraph) => `<p>${paragraph.replace(/\n/g, "<br/>")}</p>`)
    .join("");
}

function renderReport(report) {
  const sections = report.sections || [];
  const references = report.references || [];
  const limitations = report.limitations || [];
  const refCount = references.length;

  const meta = [
    `<span class="meta-pill">${sections.length} section${sections.length === 1 ? "" : "s"}</span>`,
    `<span class="meta-pill">${refCount} reference${refCount === 1 ? "" : "s"}</span>`,
    limitations.length
      ? `<span class="meta-pill">${limitations.length} limitation${limitations.length === 1 ? "" : "s"}</span>`
      : "",
  ].join("");

  const sectionHtml = sections
    .map((section) => {
      const evidence = section.evidence_ids || [];
      const evidenceBlock = evidence.length
        ? `
          <details class="evidence-details">
            <summary>${evidence.length} linked evidence passage${evidence.length === 1 ? "" : "s"}</summary>
            <div class="chip-row">${evidence.map(idChip).join("")}</div>
          </details>
        `
        : "";
      return `
        <article class="report-section">
          <h4>${esc(section.title)}</h4>
          <div class="rich-text">${renderRichText(section.content, refCount)}</div>
          ${evidenceBlock}
        </article>
      `;
    })
    .join("");

  const limitationsHtml = limitations.length
    ? `
      <div class="section-heading">Limitations</div>
      <div class="card">
        <ul class="bullet-list">
          ${limitations.map((item) => `<li>${esc(item)}</li>`).join("")}
        </ul>
      </div>
    `
    : "";

  const referencesHtml = references.length
    ? `
      <div class="section-heading">References</div>
      <ol class="reference-list">
        ${references
          .map(
            (reference, index) => `
              <li class="reference-item" id="ref-${index + 1}">
                <span class="ref-number">${index + 1}</span>
                <div class="ref-body">
                  <div class="ref-title">${esc(reference.source_title)}</div>
                  <a class="ref-url" href="${esc(reference.source_url)}" target="_blank" rel="noreferrer">${esc(reference.source_url)}</a>
                  <div class="chip-row">${(reference.evidence_ids || []).map(idChip).join("")}</div>
                </div>
              </li>
            `
          )
          .join("")}
      </ol>
    `
    : "";

  return `
    <div class="report-header">
      <h3 class="report-title">${esc(report.title)}</h3>
      <div class="report-meta">${meta}</div>
    </div>
    <div class="lead-card rich-text">${renderRichText(report.executive_summary, refCount)}</div>
    <div class="section-heading">Report body</div>
    ${sectionHtml}
    <div class="section-heading">Conclusion</div>
    <div class="card rich-text">${renderRichText(report.conclusion, refCount)}</div>
    ${limitationsHtml}
    ${referencesHtml}
  `;
}

/* ------------------------ Render: synthesis ------------------------ */

function renderFindingCard(finding) {
  return `
    <div class="finding-card">
      <div class="finding-head">
        <div class="finding-claim">${esc(finding.claim)}</div>
        <span class="badge ${esc(finding.confidence || "low")}">${esc(finding.confidence || "unknown")}</span>
      </div>
      <div class="finding-explanation">${esc(finding.explanation)}</div>
      <div class="chip-row">
        ${(finding.question_ids || [])
          .map((id) => `<span class="badge accent">${esc(id)}</span>`)
          .join("")}
        ${(finding.evidence_ids || []).map(idChip).join("")}
      </div>
    </div>
  `;
}

function renderConflictCard(conflict) {
  return `
    <div class="conflict-card">
      <div class="finding-claim">${esc(conflict.description)}</div>
      <div class="chip-row">
        ${(conflict.question_ids || [])
          .map((id) => `<span class="badge accent">${esc(id)}</span>`)
          .join("")}
        ${(conflict.evidence_ids || []).map(idChip).join("")}
      </div>
    </div>
  `;
}

function renderBulletCard(title, items, emptyText) {
  const content =
    items && items.length
      ? `<ul class="bullet-list">${items.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>`
      : `<div class="muted">${esc(emptyText || "None recorded.")}</div>`;
  return `<div class="card"><h4 class="card-title">${esc(title)}</h4>${content}</div>`;
}

function renderSynthesis(synthesis) {
  const findings = synthesis.findings || [];
  const conflicts = synthesis.unresolved_conflicts || [];

  const findingsHtml = findings.length
    ? findings.map(renderFindingCard).join("")
    : '<div class="card muted">No synthesized findings were recorded.</div>';
  const conflictsHtml = conflicts.length
    ? conflicts.map(renderConflictCard).join("")
    : '<div class="card muted">No unresolved conflicts were recorded.</div>';

  return `
    <div class="answer-card">
      <span class="eyebrow">Overall answer</span>
      <p>${esc(synthesis.overall_answer)}</p>
    </div>
    <div class="section-heading">Findings <span class="badge accent">${findings.length}</span></div>
    ${findingsHtml}
    <div class="section-heading">Unresolved conflicts <span class="badge ${conflicts.length ? "medium" : "success"}">${conflicts.length}</span></div>
    ${conflictsHtml}
    <div class="section-heading">Gaps &amp; limitations</div>
    ${renderBulletCard("Evidence gaps", synthesis.evidence_gaps, "No evidence gaps recorded.")}
    ${renderBulletCard("Limitations", synthesis.limitations, "No limitations recorded.")}
  `;
}

/* ------------------------ Render: analysis ------------------------- */

function renderAnalysis(analysis) {
  const items = analysis.question_analyses || [];
  const totalFindings =
    analysis.total_findings ??
    items.reduce((sum, item) => sum + (item.findings?.length || 0), 0);
  const totalConflicts =
    analysis.total_conflicts ??
    items.reduce((sum, item) => sum + (item.conflicts?.length || 0), 0);

  const stats = `
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-value">${items.length}</div><div class="stat-label">Questions analyzed</div></div>
      <div class="stat-card"><div class="stat-value">${totalFindings}</div><div class="stat-label">Findings</div></div>
      <div class="stat-card"><div class="stat-value">${totalConflicts}</div><div class="stat-label">Conflicts</div></div>
    </div>
  `;

  const blocks = items
    .map((item) => {
      const findings = item.findings || [];
      const conflicts = item.conflicts || [];
      const gaps = item.evidence_gaps || [];
      return `
        <div class="question-block">
          <div class="question-head">
            <span class="question-id">${esc(item.question_id)}</span>
            ${item.insufficient_evidence ? '<span class="badge low">Insufficient evidence</span>' : ""}
          </div>
          ${
            findings.length
              ? findings.map(renderFindingCard).join("")
              : '<div class="muted" style="margin-bottom:8px">No findings for this question.</div>'
          }
          ${conflicts.map(renderConflictCard).join("")}
          ${
            gaps.length
              ? `<div class="chip-row">${gaps.map((gap) => `<span class="query-chip">${esc(gap)}</span>`).join("")}</div>`
              : ""
          }
        </div>
      `;
    })
    .join("");

  return `
    <div class="muted" style="margin-bottom:12px">${esc(analysis.research_topic || "")}</div>
    ${stats}
    ${blocks || '<div class="card muted">No question analyses were recorded.</div>'}
  `;
}

/* ------------------------ Render: evidence ------------------------- */

function renderEvidence(evidence) {
  const results = evidence.question_results || [];
  const totalSources =
    evidence.total_sources_processed ??
    results.reduce((sum, item) => sum + (item.sources_processed || 0), 0);
  const totalPassages =
    evidence.total_passages ??
    results.reduce((sum, item) => sum + (item.passages?.length || 0), 0);

  const stats = `
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-value">${totalSources}</div><div class="stat-label">Sources processed</div></div>
      <div class="stat-card"><div class="stat-value">${totalPassages}</div><div class="stat-label">Evidence passages</div></div>
      <div class="stat-card"><div class="stat-value">${results.length}</div><div class="stat-label">Questions covered</div></div>
    </div>
  `;

  const blocks = results
    .map((item) => {
      const question = item.question || {};
      const passages = item.passages || [];
      const passageHtml = passages
        .map((passage) => {
          const originClass =
            passage.content_origin === "extracted_content" ? "success" : "accent";
          return `
            <div class="passage-card">
              <div class="passage-head">
                <div class="passage-source">
                  <a href="${esc(passage.source_url)}" target="_blank" rel="noreferrer">${esc(passage.source_title)}</a>
                </div>
                <div class="passage-meta">
                  <span class="badge ${originClass}">${esc(passage.content_origin)}</span>
                  <span class="score-pill">score ${fmtScore(passage.source_score)}</span>
                </div>
              </div>
              <div class="passage-text">${esc(passage.text)}</div>
              <div class="chip-row">${idChip(passage.evidence_id)}</div>
            </div>
          `;
        })
        .join("");

      return `
        <div class="question-block">
          <div class="question-head">
            <div>
              <div class="question-text">${esc(question.question || question.id || "Question")}</div>
              <div class="question-objective">${esc(question.id || "")} · ${item.sources_processed ?? 0} sources · ${item.sources_without_content ?? 0} without content</div>
            </div>
            <span class="badge accent">${passages.length} passage${passages.length === 1 ? "" : "s"}</span>
          </div>
          ${passageHtml || '<div class="muted">No usable passages were extracted for this question.</div>'}
        </div>
      `;
    })
    .join("");

  return stats + (blocks || '<div class="card muted">No evidence was processed.</div>');
}

/* ------------------------ Render: execution ------------------------ */

function extractionBadge(status) {
  const value = String(status || "unknown");
  let kind = "";
  if (value === "success") kind = "success";
  else if (value === "failed") kind = "failed";
  return `<span class="badge ${kind}">${esc(value.replaceAll("_", " "))}</span>`;
}

function renderExecution(execution) {
  const results = execution.question_results || [];
  const totalQuestions = execution.total_questions ?? results.length;
  const totalSources =
    execution.total_sources ??
    results.reduce((sum, item) => sum + (item.sources?.length || 0), 0);
  const totalQueries = results.reduce(
    (sum, item) => sum + (item.executed_queries?.length || 0),
    0
  );

  const stats = `
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-value">${totalQuestions}</div><div class="stat-label">Questions</div></div>
      <div class="stat-card"><div class="stat-value">${totalQueries}</div><div class="stat-label">Queries executed</div></div>
      <div class="stat-card"><div class="stat-value">${totalSources}</div><div class="stat-label">Sources gathered</div></div>
    </div>
  `;

  const blocks = results
    .map((item) => {
      const question = item.question || {};
      const queries = item.executed_queries || [];
      const sources = item.sources || [];
      const sourceHtml = sources
        .map(
          (source) => `
            <li class="source-item">
              <div class="source-main">
                <a class="source-title" href="${esc(source.url)}" target="_blank" rel="noreferrer">${esc(source.title)}</a>
                <a class="source-url" href="${esc(source.url)}" target="_blank" rel="noreferrer">${esc(source.url)}</a>
              </div>
              <div class="source-side">
                ${extractionBadge(source.extraction_status)}
                <span class="score-pill">${fmtScore(source.score)}</span>
              </div>
            </li>
          `
        )
        .join("");

      return `
        <div class="question-block">
          <div class="question-head">
            <div>
              <div class="question-text">${esc(question.question || "Question")}</div>
              <div class="question-objective">${esc(question.id || "")} · ${esc(question.objective || "")}</div>
            </div>
            <span class="badge accent">${sources.length} source${sources.length === 1 ? "" : "s"}</span>
          </div>
          ${
            queries.length
              ? `<div class="query-list">${queries.map((query) => `<span class="query-chip">${esc(query)}</span>`).join("")}</div>`
              : ""
          }
          ${
            sourceHtml
              ? `<ul class="source-list">${sourceHtml}</ul>`
              : '<div class="muted">No sources were returned for this question.</div>'
          }
        </div>
      `;
    })
    .join("");

  return stats + (blocks || '<div class="card muted">No research execution was recorded.</div>');
}

/* --------------------------- Render: plan -------------------------- */

function renderPlan(plan) {
  const questions = plan.questions || [];
  const totalQueries = questions.reduce(
    (sum, question) => sum + (question.search_queries?.length || 0),
    0
  );
  const stats = `
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-value">${questions.length}</div><div class="stat-label">Research questions</div></div>
      <div class="stat-card"><div class="stat-value">${totalQueries}</div><div class="stat-label">Search queries</div></div>
    </div>
  `;

  const blocks = questions
    .map((question) => {
      const strategy = question.search_strategy || "deep";
      return `
        <div class="question-block">
          <div class="question-head">
            <span class="question-id">${esc(question.id)}</span>
            <span class="badge ${esc(strategy)}">${esc(strategy)} search</span>
          </div>
          <div class="question-text">${esc(question.question)}</div>
          <div class="question-objective">${esc(question.objective)}</div>
          <div class="query-list">
            ${(question.search_queries || [])
              .map((query) => `<span class="query-chip">${esc(query)}</span>`)
              .join("")}
          </div>
        </div>
      `;
    })
    .join("");

  return `
    <div class="muted" style="margin-bottom:12px">${esc(plan.research_topic || "")}</div>
    ${stats}
    ${blocks || '<div class="card muted">No plan questions were recorded.</div>'}
  `;
}

/* ------------------------- Markdown export ------------------------- */

function buildReportMarkdown(report) {
  const lines = [`# ${report.title}`, "", report.executive_summary, ""];
  for (const section of report.sections || []) {
    lines.push(`## ${section.title}`, "", section.content, "");
  }
  lines.push("## Conclusion", "", report.conclusion, "");
  if (report.limitations?.length) {
    lines.push("## Limitations", "");
    for (const limitation of report.limitations) {
      lines.push(`- ${limitation}`);
    }
    lines.push("");
  }
  if (report.references?.length) {
    lines.push("## References", "");
    report.references.forEach((reference, index) => {
      lines.push(
        `${index + 1}. [${reference.source_title}](${reference.source_url})`
      );
    });
  }
  return lines.join("\n");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    /* fall back below */
  }
  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  document.body.removeChild(textarea);
  return ok;
}

function downloadMarkdown(markdown, title) {
  const slug = String(title || "research-report")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60) || "research-report";
  const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${slug}.md`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

/* ----------------------------- History ----------------------------- */

function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function persistHistory() {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(state.history));
  } catch {
    try {
      const slim = state.history.map(({ result, ...rest }) => rest);
      localStorage.setItem(HISTORY_KEY, JSON.stringify(slim));
    } catch {
      /* ignore storage errors */
    }
  }
}

function renderHistory() {
  const list = $("historyList");
  const empty = $("historyEmpty");
  if (!state.history.length) {
    list.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");
  list.innerHTML = state.history
    .map(
      (item) => `
        <button type="button" class="history-item ${item.id === state.currentHistoryId ? "active" : ""}" data-id="${esc(item.id)}" title="${esc(item.query)}">
          <span class="history-title">${esc(item.query)}</span>
          <span class="history-meta">${esc(formatTime(item.timestamp))}</span>
        </button>
      `
    )
    .join("");
}

function saveCurrentSession() {
  if (!state.threadId || !state.query) return;
  const item = {
    id: state.threadId,
    query: state.query,
    timestamp: Date.now(),
    stepCount: state.stepCount,
    result: state.result,
  };
  state.history = [
    item,
    ...state.history.filter((entry) => entry.id !== item.id),
  ].slice(0, MAX_HISTORY);
  state.currentHistoryId = item.id;
  persistHistory();
  renderHistory();
}

function loadHistoryItem(id) {
  if (state.running) return;
  const item = state.history.find((entry) => entry.id === id);
  if (!item) return;

  showError("");
  hideClarification();
  resetStages();
  markAllStagesDone();
  state.stepCount = item.stepCount ?? STAGES.length;
  state.threadId = item.id;
  state.query = item.query;
  state.result = item.result || {};
  state.activeTab = null;
  state.userSelectedTab = false;
  state.clarification = null;
  state.currentHistoryId = item.id;
  $("queryInput").value = item.query || "";
  autoResize($("queryInput"));
  showWorkspace();
  setStatus("complete", "Complete");
  renderPipeline();
  renderTabs();
  renderResultsContent();
  renderHistory();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

/* ---------------------------- Listeners ---------------------------- */

function bindEvents() {
  RUN_IDLE_HTML = $("runBtn").innerHTML;
  RESUME_IDLE_HTML = $("resumeBtn").innerHTML;

  $("themeToggle").addEventListener("click", toggleTheme);
  $("newResearchBtn").addEventListener("click", resetWorkspace);
  $("errorDismiss").addEventListener("click", () => showError(""));
  $("resumeBtn").addEventListener("click", continueResearch);

  $("composer").addEventListener("submit", (event) => {
    event.preventDefault();
    if (state.running) return;
    const query = $("queryInput").value.trim();
    if (!query) {
      showError("Enter a research question first.");
      $("queryInput").focus();
      return;
    }
    startRun(query);
  });

  $("queryInput").addEventListener("input", () => {
    autoResize($("queryInput"));
  });

  $("queryInput").addEventListener("keydown", (event) => {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.isComposing
    ) {
      event.preventDefault();
      $("composer").requestSubmit();
    }
  });

  $("answerInput").addEventListener("keydown", (event) => {
    if (
      event.key === "Enter" &&
      (event.ctrlKey || event.metaKey) &&
      !event.isComposing
    ) {
      event.preventDefault();
      continueResearch();
    }
  });

  $("suggestions").addEventListener("click", (event) => {
    const chip = event.target.closest(".suggestion");
    if (!chip || state.running) return;
    $("queryInput").value = chip.dataset.query || "";
    autoResize($("queryInput"));
    $("queryInput").focus();
    showError("");
  });

  $("tabs").addEventListener("click", (event) => {
    const tab = event.target.closest("[data-tab]");
    if (!tab) return;
    state.activeTab = tab.dataset.tab;
    state.userSelectedTab = true;
    renderTabs();
    renderResultsContent();
  });

  $("resultActions").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-action]");
    if (!button || !state.result.report) return;
    const markdown = buildReportMarkdown(state.result.report);
    if (button.dataset.action === "copy") {
      const copied = await copyText(markdown);
      showToast(copied ? "Markdown copied" : "Could not copy Markdown");
    } else if (button.dataset.action === "download") {
      downloadMarkdown(markdown, state.result.report.title);
      showToast("Download started");
    }
  });

  $("historyList").addEventListener("click", (event) => {
    const button = event.target.closest("[data-id]");
    if (!button) return;
    loadHistoryItem(button.dataset.id);
  });
}

function init() {
  initTheme();
  state.history = loadHistory();
  resetStages();
  renderPipeline();
  renderHistory();
  bindEvents();
  autoResize($("queryInput"));
}

init();
