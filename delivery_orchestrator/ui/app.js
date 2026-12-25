const labels = {
  en: {
    brand: "AI Iteration Cockpit", workspace: "Iteration workspace", cockpit: "Iteration cockpit",
    overview: "Overview", decisions: "Decisions", slices: "Slice orchestration",
    evidence: "Candidate evidence", activity: "Activity", waiting: "Loading iteration",
    iterationId: "Iteration ID", planned: "Planned slices", finished: "Completed", requiresAction: "Needs action",
    workflow: "Delivery workflow", plan_review: "Plan review", build: "Execute slices",
    integrate: "Integrate", verify: "Verify", candidate_review: "Candidate review",
    publish: "Prepare delivery", complete: "Ready", blocked: "Blocked", skipped: "Skipped",
    simulation: "Simulation", repository: "Repository run", pending: "Pending", running: "Running",
    done: "Done", failed: "Failed", noReview: "No action required", needsReview: "Awaiting operator",
    needsRetry: "Step needs attention", reviewPlan: "Check the slice instructions, file scopes and dependencies before starting.",
    reviewCandidate: "The checks passed for this candidate. Confirm the commit to prepare delivery.",
    idle: "The workflow will pause here when a step needs your approval or a retry.",
    delivered: "The candidate is ready for handoff.",
    planDigest: "Plan digest", candidateCommit: "Commit SHA", approvePlan: "Approve plan",
    approveCandidate: "Approve candidate", retry: "Retry step", baseline: "Baseline",
    candidate: "Candidate", verification: "Verification", waitingIntegration: "Pending integration",
    approval: "Approval", localOperator: "Local operator", delivery: "Delivery", local: "Local candidate",
    simulated: "Simulation complete", pullRequest: "Open pull request", noDependencies: "No prerequisites",
    prerequisites: "Depends on", scope: "Scope", attempt: "Passed on attempt",
    level: "Dependency level", unavailable: "Could not read iteration status.",
    demoTitle: "Trail park visitor guide", demoFailure: "The demo includes a failed check. Retry verification to continue.",
    catalog: "Add a catalog of public trail names.", weather: "Add labels for weather conditions.",
    guide: "Connect both to a visitor guide.",
    wmsTitle: "WMS cycle-count delivery",
  },
  zh: {
    brand: "AI 自动化迭代驾驶舱", workspace: "迭代工作台", cockpit: "迭代驾驶舱",
    overview: "迭代总览", decisions: "待拍板", slices: "切片编排",
    evidence: "候选版本证据", activity: "运行记录", waiting: "正在载入迭代",
    iterationId: "迭代编号", planned: "计划切片", finished: "已完成", requiresAction: "待处理",
    workflow: "交付流程", plan_review: "计划审批", build: "执行切片",
    integrate: "集成", verify: "验收", candidate_review: "候选审批",
    publish: "准备交付", complete: "交付就绪", blocked: "已阻塞", skipped: "已跳过",
    simulation: "模拟演示", repository: "仓库迭代", pending: "待执行", running: "执行中",
    done: "已完成", failed: "失败", noReview: "暂无待处理", needsReview: "等待人工操作",
    needsRetry: "验收或执行受阻", reviewPlan: "先核对下方的切片任务、改动范围和依赖，再批准启动。",
    reviewCandidate: "候选版本已通过验收。核对提交后，批准进入交付。",
    idle: "流程需要审批或重试时，会在这里等待你处理。",
    delivered: "候选版本已准备好，可以交付。",
    planDigest: "计划指纹", candidateCommit: "提交 SHA", approvePlan: "批准计划",
    approveCandidate: "批准候选版本", retry: "重试此步骤", baseline: "基线版本",
    candidate: "候选版本", verification: "验收", waitingIntegration: "等待集成",
    approval: "审批人", localOperator: "本机操作者", delivery: "交付结果", local: "本地候选版本",
    simulated: "演示交付完成", pullRequest: "打开合并请求", noDependencies: "无前置依赖",
    prerequisites: "依赖", scope: "改动范围", attempt: "通过于第",
    level: "依赖层级", unavailable: "暂时无法读取迭代状态。",
    demoTitle: "步道公园访客指南", demoFailure: "演示预设了首次验收失败。点击重试可继续。",
    catalog: "整理开放步道的名称清单。", weather: "添加天气状况标签。", guide: "把步道清单和天气标签汇总到访客指南。",
    wmsTitle: "WMS 库位盘点迭代",
    "count-rules": "校验盘点数据，实盘数量与账面数量不一致时记录差异。",
    "count-queue": "展示待盘点库位，并防止盘点结果重复提交。",
    "variance-review-service": "按已选规则处理盘点差异，并记录人工决策。",
    "variance-review-console": "在仓储操作台展示差异、处理结果和当前状态。",
  },
};
const eventNames = {
  "iteration.created": "迭代已创建", "approval.granted": "人工审批通过", "retry.requested": "已请求重试",
  "slices.started": "切片开始执行", "slice.done": "切片已完成", "slice.failed": "切片执行失败",
  "slices.complete": "所有切片完成", "integrate.started": "开始集成", "integrate.failed": "集成失败",
  "candidate.created": "候选版本已生成", "verify.started": "开始验收", "verify.failed": "验收失败",
  "verification.passed": "验收已通过", "publish.started": "准备交付", "publish.failed": "交付准备失败",
  "delivery.ready": "交付就绪", "worker.interrupted": "执行中断",
};
const steps = ["plan_review", "build", "integrate", "verify", "candidate_review", "publish", "complete"];
const approvalKeys = { plan_review: "plan", candidate_review: "candidate" };
const element = (id) => document.getElementById(id);
const copy = (key) => labels[language][key];
let language = navigator.language.toLowerCase().startsWith("zh") ? "zh" : "en";
try {
  const saved = sessionStorage.getItem("cockpit.language");
  if (saved === "zh" || saved === "en") language = saved;
} catch { /* Storage is optional in private browsing. */ }
if (window.matchMedia("(max-width: 690px)").matches) document.querySelector(".workflow").open = false;
let current;
let sending = false;
let refreshing = false;
let connectionError = false;
let lastSequence = -1;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function showError(message) {
  element("error").textContent = message;
  element("error").hidden = !message;
}

function activateNavigation() {
  const active = location.hash || "#overview";
  for (const link of element("navigation").querySelectorAll("a")) {
    if (link.getAttribute("href") === active) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

function localize() {
  document.documentElement.lang = language === "zh" ? "zh-CN" : "en";
  for (const label of document.querySelectorAll("[data-label]")) label.textContent = copy(label.dataset.label);
  const toggle = element("locale");
  toggle.textContent = language === "zh" ? "EN" : "中文";
  toggle.setAttribute("aria-label", language === "zh" ? "切换到英文" : "Switch to Chinese");
  element("navigation").setAttribute("aria-label", language === "zh" ? "工作台导航" : "Workspace navigation");
  if (current) render(current, true);
}

function renderSteps(state, failed) {
  const selected = steps.indexOf(state.phase);
  element("steps").replaceChildren(...steps.map((key, index) => {
    const step = node("li");
    const skipped = index < selected && key in approvalKeys && !state.approvals[approvalKeys[key]];
    const stage = index < selected ? (skipped ? "skipped" : "done")
      : index === selected ? (failed ? "blocked" : "current") : "pending";
    step.dataset.state = stage;
    if (index === selected) step.setAttribute("aria-current", "step");
    const dot = node("span", stage === "done" ? "✓" : stage === "blocked" ? "!" : stage === "skipped" ? "–" : "·", "step-dot");
    dot.setAttribute("aria-hidden", "true");
    step.append(dot, node("span", skipped ? copy(key) + " · " + copy("skipped") : copy(key)));
    return step;
  }));
}

function describedFailure(message) {
  if (language === "zh" && message.startsWith("Simulated failing assertion.")) return copy("demoFailure");
  return message;
}

function renderDecision(state, failures) {
  const failed = state.operation.status === "failed" || failures.length > 0;
  const isPlan = state.phase === "plan_review";
  const isReview = isPlan || state.phase === "candidate_review";
  const needsAction = failed || isReview;
  const isDone = state.phase === "complete";
  const decision = element("decision-state");

  const action = element("action");
  action.dataset.state = failed ? "blocked" : isReview ? "review" : "idle";
  decision.textContent = copy(needsAction ? "needsReview" : "noReview");
  decision.dataset.active = needsAction;
  element("action-title").textContent = copy(failed ? "needsRetry" : isReview ? state.phase : isDone ? "complete" : "noReview");
  element("action-detail").textContent = failed
    ? describedFailure(state.operation.error || failures.map((job) => job.id + ": " + job.error).join(" · "))
    : copy(isReview ? (isPlan ? "reviewPlan" : "reviewCandidate") : isDone ? "delivered" : "idle");
  element("action-subject").hidden = !isReview;
  element("subject-label").textContent = copy(isPlan ? "planDigest" : "candidateCommit");
  element("subject").textContent = isPlan ? state.plan_digest : isReview ? state.candidate.commit : "";
  const button = element("action-button");
  button.hidden = !needsAction;
  button.textContent = copy(failed ? "retry" : isPlan ? "approvePlan" : "approveCandidate");
  button.dataset.action = failed ? "retry" : "approve";

  element("metric-action").textContent = needsAction ? "1" : "0";
  element("metric-action").dataset.active = needsAction;
  element("nav-attention").textContent = "1";
  element("nav-attention").hidden = !needsAction;
  return failed;
}

function renderEvidence(state) {
  const list = element("evidence");
  list.replaceChildren();
  const row = (key, value) => {
    const cell = node("dd");
    cell.append(value);
    const group = node("div", undefined, "evidence-row");
    group.append(node("dt", copy(key)), cell);
    list.append(group);
  };
  row("baseline", node("code", state.baseline));
  row("candidate", state.candidate ? node("code", state.candidate.commit) : copy("waitingIntegration"));
  const proof = state.evidence
    ? (language === "zh" ? "第 " + state.evidence.attempt + " 次验收通过" : copy("attempt") + " " + state.evidence.attempt)
    : state.phase === "verify" && state.operation.status === "failed" ? copy("failed") : copy("pending");
  row("verification", proof);
  if (state.approvals.candidate) {
    const actor = state.approvals.candidate.actor;
    row("approval", actor === "local operator" ? copy("localOperator") : actor);
  }
  if (state.receipt) {
    if (state.receipt.url && /^https:\/\//.test(state.receipt.url)) {
      const link = node("a", copy("pullRequest"));
      link.href = state.receipt.url;
      row("delivery", link);
    } else {
      row("delivery", labels[language][state.receipt.kind] || state.receipt.kind);
    }
  }
}

function demoTitle(state) {
  if (state.mode !== "demo") return state.title;
  if (state.title === labels.en.wmsTitle) return copy("wmsTitle");
  if (state.title === labels.en.demoTitle) return copy("demoTitle");
  return state.title;
}

function sliceTask(state, job) {
  if (state.mode !== "demo") return job.task;
  if (state.title === labels.en.demoTitle) return copy(job.id) || job.task;
  if (state.title === labels.en.wmsTitle) {
    const logical = job.slice || job.id;
    const key = logical === "variance-review"
      ? logical + (job.repository === "warehouse-service" ? "-service" : "-console") : logical;
    return copy(key) || job.task;
  }
  return job.task;
}

function renderSlices(state) {
  const levels = new Map();
  const groups = [];
  for (const key of state.order) {
    const job = state.jobs[key];
    const level = Math.max(0, ...job.needs.map((dep) => levels.get(dep) + 1));
    levels.set(key, level);
    if (!groups[level]) groups[level] = [];
    groups[level].push(job);
  }

  const jobCard = (job) => {
    const item = node("li", undefined, "slice");
    const head = node("div", undefined, "slice-head");
    const badge = node("span", job.status === "waiting" ? fullCopy("waitingOperator") : copy(job.status), "job-status");
    badge.dataset.status = job.status;
    head.append(node("strong", job.id), badge);
    item.append(
      head,
      node("p", sliceTask(state, job)),
      node("small", job.needs.length ? copy("prerequisites") + " · " + job.needs.join(", ") : copy("noDependencies")),
      node("small", copy("scope") + " · " + job.scopes.join(", ")),
    );
    if (job.repository) item.append(node("small", fullCopy("repositoryLabel") + " · " + job.repository));
    if (job.steps && Object.keys(job.steps).length) {
      const path = Object.keys(job.steps).map((step) => "✓ " + step).join("  ·  ");
      item.append(node("small", path, "sop-progress"));
    }
    if (job.commit) item.append(node("code", job.commit.slice(0, 12)));
    return item;
  };

  element("slices").replaceChildren(...groups.map((group, level) => {
    const wave = node("section", undefined, "wave");
    const cardList = node("ul");
    cardList.append(...group.map(jobCard));
    wave.append(node("h3", copy("level") + " " + (level + 1)), cardList);
    return wave;
  }));
}

function renderEvents(events) {
  element("events").replaceChildren(...events.slice().reverse().map((event) => {
    const item = node("li");
    const time = node("time", new Date(event.at).toLocaleTimeString(document.documentElement.lang, { hour12: false }));
    time.dateTime = event.at;
    const body = node("div");
    const label = language === "zh" ? eventNames[event.kind] : null;
    body.append(node("strong", label || event.kind.replaceAll(".", " ")), node("p", describedFailure(event.detail)));
    item.append(time, body);
    return item;
  }));
}

function render(data, force = false) {
  const { state, events } = data;
  const sequence = events.at(-1)?.seq ?? 0;
  if (!force && sequence <= lastSequence) return;
  current = data;
  lastSequence = sequence;
  if (state.pipeline === 2) {
    renderPipeline(state, events);
    return;
  }
  const jobs = Object.values(state.jobs);
  const done = jobs.filter((job) => job.status === "done").length;
  const failed = renderDecision(state, jobs.filter((job) => job.status === "failed"));
  const status = failed ? "blocked" : state.phase;
  const title = demoTitle(state);

  element("mode").textContent = copy(state.mode === "demo" ? "simulation" : "repository");
  element("title").textContent = title;
  element("iteration").textContent = state.id;
  element("status").textContent = copy(status);
  element("status").dataset.state = status;
  element("metric-planned").textContent = jobs.length;
  element("metric-finished").textContent = done;
  element("slice-summary").textContent = done + " / " + jobs.length + " " + copy("done");
  document.title = title + " · " + copy("brand");
  renderSteps(state, failed);
  renderEvidence(state);
  renderSlices(state);
  renderEvents(events);
}

async function refresh() {
  if (refreshing) return;
  refreshing = true;
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error(copy("unavailable"));
    render(await response.json());
    if (connectionError) showError("");
    connectionError = false;
  } catch {
    connectionError = true;
    showError(copy("unavailable"));
  } finally {
    refreshing = false;
  }
}

element("action-button").addEventListener("click", async (event) => {
  if (sending || !current) return;
  const button = event.currentTarget;
  sending = true;
  button.disabled = true;
  showError("");
  try {
    const response = await fetch("/api/" + button.dataset.action, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Delivery-Token": current.csrf },
      body: JSON.stringify({ subject: element("subject").textContent }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    await refresh();
  } catch (error) {
    showError(error.message);
  } finally {
    sending = false;
    button.disabled = false;
  }
});

element("locale").addEventListener("click", () => {
  language = language === "zh" ? "en" : "zh";
  try { sessionStorage.setItem("cockpit.language", language); } catch { /* Continue without storage. */ }
  localize();
});
window.addEventListener("hashchange", activateNavigation);

activateNavigation();
localize();
refresh();
setInterval(refresh, 1000);
