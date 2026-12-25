const pipelinePhases = [
  "outline", "design", "plan", "build", "integrate", "test_request", "test_merge",
  "build_check", "deploy_check", "acceptance", "release_request", "release_merge",
  "production_signoff", "complete",
];
const fullLabels = {
  en: {
    outline: "Clarify", design: "Technical design", plan: "Plan slices", build: "Slice SOP",
    integrate: "Integrate", test_request: "Test requests", test_merge: "Test handoff",
    build_check: "Build check", deploy_check: "Deployment check", acceptance: "Acceptance",
    release_request: "Release requests", release_merge: "Release handoff",
    production_signoff: "Production sign-off", complete: "Complete",
    designPanel: "Requirement and technical design", currentOutline: "Requirement outline",
    requirementDigest: "Requirement snapshot", waitingOperator: "Awaiting decision",
    waitingExternal: "Awaiting external evidence", paused: "Paused", pause: "Pause",
    resume: "Resume", optionRequired: "Choose an answer", note: "Evidence or reason",
    submit: "Confirm answer", repositoryLabel: "Repository", ledger: "Acceptance and follow-up",
    pendingPlan: "Slices appear here after the planner prepares a proposal.",
    test: "Test", release: "Release", buildEvidence: "Build verification", deployEvidence: "Deployment verification",
    acceptanceEvidence: "Acceptance report", manual: "Awaiting manual check", deferred: "Deferred",
    passed: "Passed", simulatedFullTitle: "Trail park delivery",
    languageQuestion: "Which language should the visitor guide use first?",
    varianceQuestion: "How should a count variance be handled?",
    "supervisor-review": "Send to a supervisor for approval", "record-only": "Record for later review",
    recount: "Send back for a recount", "duplicate-count-submit": "Repeat submission guard",
    "variance-audit-review": "Variance disposition and audit review",
    designQuestion: "Approve the technical design or request changes",
    approve: "Approve", revise: "Request revision", confirm: "Confirm manual evidence",
    defer: "Record for follow-up", retry: "Retry", both: "Both languages", en: "English", zh: "Chinese",
    signoffQuestion: "Sign off production verification", unitReview: "Review the implementation and checks",
    download: "Download", importDesign: "Import revised design", revisionHistory: "Design revisions",
    delegatedApprovals: "Delegated approvals",
    definitionVersion: "Case version",
    caseChanged: "The case or candidate changed. Check the current result before confirming.",

  },
  zh: {
    outline: "需求澄清", design: "技术方案", plan: "切片规划", build: "切片 SOP",
    integrate: "顺序集成", test_request: "测试请求", test_merge: "确认测试合入",
    build_check: "构建核验", deploy_check: "部署核验", acceptance: "功能验收",
    release_request: "发布请求", release_merge: "确认发布合入",
    production_signoff: "生产签收", complete: "交付完成",
    designPanel: "需求与技术方案", currentOutline: "需求大纲", requirementDigest: "需求快照",
    waitingOperator: "等待拍板", waitingExternal: "等待外部证据", paused: "已暂停", pause: "暂停",
    resume: "恢复", optionRequired: "请选择处理方式", note: "补充说明或证据",
    submit: "确认答复", repositoryLabel: "仓库", ledger: "验收与延后项",
    pendingPlan: "切片计划生成后会在这里显示。",
    test: "测试", release: "发布", buildEvidence: "构建核验", deployEvidence: "部署核验",
    acceptanceEvidence: "功能验收", manual: "待人工核验", deferred: "已延后",
    passed: "已通过", simulatedFullTitle: "步道公园双仓库交付",
    languageQuestion: "访客指南优先支持哪种语言？", designQuestion: "确认技术方案，或者提交修改意见",
    varianceQuestion: "发现盘点差异时，怎么处理？",
    "supervisor-review": "提交仓库主管审批", "record-only": "暂只登记差异，后续处理",
    recount: "退回盘点员重新盘点", "duplicate-count-submit": "防止盘点结果重复提交",
    "variance-audit-review": "核对差异处理结果与审计记录",
    approve: "批准", revise: "要求修订", confirm: "确认人工验收证据",
    defer: "记入延后项", retry: "重新检查", both: "中英双语", en: "英文", zh: "中文",
    signoffQuestion: "确认生产签收并填写证据", unitReview: "确认这个切片的实现和检查结果",
    download: "下载", importDesign: "导入修订版方案", revisionHistory: "方案版本",
    delegatedApprovals: "授权代办",
    definitionVersion: "用例版本",
    caseChanged: "验收用例或候选版本已变化。请按当前要求重新核对。",

  },
};
const decisionDrafts = new Map();
const fullCopy = (key) => fullLabels[language][key];

function pipelineCardTitle(card) {
  const known = {
    "design-review": "designQuestion", "production-signoff": "signoffQuestion",
    ...(current.state.mode === "demo"
      ? { language: "languageQuestion", "variance-policy": "varianceQuestion", review: "unitReview" }
      : {}),
  };
  if (known[card.question]) return fullCopy(known[card.question]);
  if (language === "zh") {
    if (card.unit && card.review_changed) return "审批后代码有变化，请重新核对 · " + card.owner;
    if (card.case) return "处理验收用例 · " + (fullCopy(card.case) || card.case);
    if (card.question === "freeze-plan") return "确认冻结此切片计划";
    if (card.question === "test-merge") return "确认测试请求已合入";
    if (card.question === "release-merge") return "确认发布请求已合入";
    if (card.question === "prepare-test-request") return "批准创建测试请求";
    if (card.question === "prepare-release-request") return "批准创建发布请求";
  }
  return card.title;
}

async function pipelineAction(action, payload = {}) {
  if (sending) return;
  sending = true;
  showError("");
  try {
    const response = await fetch("/api/" + action, {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Delivery-Token": current.csrf},
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    if (payload.card) decisionDrafts.delete(payload.card);
    await refresh();
  } catch (error) {
    showError(error.message);
  } finally {
    sending = false;
  }
}

function renderFullCards(cards) {
  const host = element("decision-cards");
  host.hidden = cards.length === 0;
  host.replaceChildren(...cards.map((card) => {
    const draft = decisionDrafts.get(card.id) || { option: "", note: "" };
    decisionDrafts.set(card.id, draft);
    const form = node("form", undefined, "action full-card");
    form.dataset.state = "review";
    const choices = node("fieldset");
    choices.append(node("legend", pipelineCardTitle(card)));
    if (card.unit) choices.append(node("p", card.unit));
    if (card.case) {
      const entry = current.state.ledger[card.case];
      if (entry.status === "failed") form.dataset.state = "blocked";
      choices.append(node("strong", fullCopy(entry.status) || copy(entry.status)));
      if (card.review_changed) choices.append(node("p", fullCopy("caseChanged")));
      appendCaseDetails(choices, entry);
    }
    for (const [key, label] of Object.entries(card.options)) {
      const line = node("label", undefined, "decision-option");
      const input = node("input");
      input.type = "radio";
      input.name = "decision-option";
      input.value = key;
      input.required = true;
      input.checked = draft.option === key;
      input.addEventListener("change", () => { draft.option = key; });
      const translated = card.action || card.unit || ["language", "variance-policy"].includes(card.question);
      line.append(input, node("span", translated ? fullCopy(key) || label : label));
      choices.append(line);
    }

    const noteLabel = node("label", fullCopy("note"), "decision-note");
    const note = node("textarea");
    note.maxLength = 2000;
    note.rows = 2;
    note.value = draft.note;
    note.required = Boolean(card.note_required);
    note.addEventListener("input", () => { draft.note = note.value; });
    noteLabel.append(note);
    const submit = node("button", fullCopy("submit"), "primary");
    submit.type = "submit";
    form.append(choices, noteLabel, submit);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!draft.option || !form.reportValidity()) return;
      submit.disabled = true;
      await pipelineAction("answer", { card: card.id, subject: card.subject, option: draft.option, note: draft.note });
      submit.disabled = false;
    });
    return form;
  }));
}

function appendEvidence(list, label, value) {
  const group = node("div", undefined, "evidence-row");
  const cell = node("dd");
  cell.append(value);
  group.append(node("dt", label), cell);
  list.append(group);
}

function appendCaseDetails(parent, entry) {
  const version = entry.definition_version ?? entry.version;
  if (version != null) parent.append(node("p", fullCopy("definitionVersion") + " · " + version));
  for (const value of [entry.description, entry.criteria, entry.acceptance_criteria]) {
    if (value != null) parent.append(node("p", typeof value === "string" ? value : JSON.stringify(value)));
  }
}

function evidenceStatus(state, phase) {
  if (state.stage_evidence[phase]) return fullCopy("passed");
  if (state.phase !== phase) return copy("pending");
  const status = state.operation.status;
  if (status === "external") return fullCopy("waitingExternal");
  if (status === "failed" || status === "running") return copy(status);
  if (status === "waiting") {
    // A report can contain both failed cases and manual checks.
    if (phase === "acceptance") {
      const statuses = new Set(Object.values(state.ledger).map(entry => entry.status));
      const open = ["failed", "manual", "deferred"].filter(key => statuses.has(key));
      if (open.length) return open.map(key => fullCopy(key) || copy(key)).join(" · ");
    }
    return fullCopy("waitingOperator");
  }
  return copy("pending");
}

function renderFullEvidence(state) {
  const list = element("evidence");
  list.replaceChildren();
  for (const [repo, refs] of Object.entries(state.baselines)) {
    const value = node("div", undefined, "candidate-ref");
    value.append(node("code", state.candidates[repo]?.commit || refs.base));
    for (const environment of ["test", "release"]) {
      const result = state.requests[environment][repo];
      if (result?.url && /^https:\/\//.test(result.url)) {
        const link = node("a", fullCopy(environment));
        link.href = result.url;
        value.append(link);
      } else if (result) {
        value.append(node("small", fullCopy(environment) + " · " + (state.merges[environment][repo] ? fullCopy("passed") : copy("pending"))));
      }
    }
    appendEvidence(list, repo, value);
  }

  const phases = {build_check: "buildEvidence", deploy_check: "deployEvidence", acceptance: "acceptanceEvidence"};
  for (const [phase, label] of Object.entries(phases)) {
    appendEvidence(list, fullCopy(label), evidenceStatus(state, phase));
  }

  const delegated = Object.entries(state.approvals).filter(([, item]) => item.authorized_by);
  if (delegated.length) {
    appendEvidence(list, fullCopy("delegatedApprovals"), delegated.map(([action]) => action).join(" · "));
  }
  const entries = Object.values(state.ledger);
  element("ledger-panel").hidden = entries.length === 0;
  element("ledger-label").textContent = fullCopy("ledger");
  element("ledger").replaceChildren(...entries.map((entry) => {
    const row = node("li");
    row.append(node("strong", fullCopy(entry.id) || entry.id), node("span", fullCopy(entry.status) || copy(entry.status)));
    appendCaseDetails(row, entry);
    if (entry.resolution) row.append(node("p", entry.resolution));
    return row;
  }));
}

function renderArtifacts(state) {
  element("nav-design").hidden = false;
  element("nav-design-label").textContent = fullCopy("designPanel");
  element("design-panel").hidden = false;
  element("design-label").textContent = fullCopy("designPanel");
  const host = element("design-artifacts");
  const proof = node("p", fullCopy("requirementDigest") + " · ", "artifact-fingerprint");
  proof.append(node("code", state.requirement_digest));
  host.replaceChildren(proof);
  for (const [name, key] of [["outline", "currentOutline"], ["design", "design"]]) {
    const artifact = state[name];
    if (!artifact) continue;
    const panel = node("details");
    const download = node("a", fullCopy("download"), "artifact-download");
    download.href = "/api/artifacts/" + name;
    panel.append(node("summary", fullCopy(key)), node("pre", artifact.content), download);
    if (state.phase === "outline" || state.phase === "design") panel.open = true;
    host.append(panel);
  }
  if (state.design_revisions.length) {
    const count = node("p", fullCopy("revisionHistory") + " · " + state.design_revisions.length, "section-status empty-slices");
    host.append(count);
  }
  if (state.phase === "design" && state.operation.status !== "running") {
    const label = node("label", fullCopy("importDesign"), "artifact-import");
    const file = node("input");
    file.type = "file";
    file.accept = ".md,.txt,text/plain,text/markdown";
    file.addEventListener("change", async () => {
      if (!file.files.length) return;
      await pipelineAction("import-design", { content: await file.files[0].text() });
    });
    label.append(file);
    host.append(label);
  }
}

function renderPipeline(state, events) {
  const cards = Object.values(state.decisions).filter((card) => card.status === "open");
  const jobs = Object.values(state.jobs);
  const done = jobs.filter((job) => job.status === "done").length;
  const failed = state.operation.status === "failed" || jobs.some((job) => job.status === "failed");
  const pending = cards.length + Number(failed);
  const selected = pipelinePhases.indexOf(state.phase);
  const title = state.mode === "demo" && state.title === "Trail park full delivery"
    ? fullCopy("simulatedFullTitle") : demoTitle(state);
  const stateLabel = state.paused ? fullCopy("paused") : failed ? copy("blocked")
    : state.operation.status === "external" ? fullCopy("waitingExternal") : fullCopy(state.phase);

  element("mode").textContent = copy(state.mode === "demo" ? "simulation" : "repository");
  element("title").textContent = title;
  document.title = title + " · " + copy("brand");
  element("iteration").textContent = state.id;
  element("status").textContent = stateLabel;
  element("status").dataset.state = failed || state.paused ? "blocked" : state.phase;
  element("metric-planned").textContent = jobs.length;
  element("metric-finished").textContent = done;
  element("metric-action").textContent = pending;
  element("metric-action").dataset.active = pending > 0;
  element("nav-attention").textContent = pending;
  element("nav-attention").hidden = pending === 0;
  element("slice-summary").textContent = done + " / " + jobs.length + " " + copy("done");

  const control = element("pipeline-control");
  control.hidden = state.phase === "complete";
  control.textContent = fullCopy(state.paused ? "resume" : "pause");
  control.onclick = () => pipelineAction(state.paused ? "resume" : "pause");

  element("steps").classList.add("extended");
  element("steps").replaceChildren(...pipelinePhases.map((phase, index) => {
    const step = node("li");
    const status = index < selected ? "done" : index === selected ? (failed ? "blocked" : "current") : "pending";
    step.dataset.state = status;
    if (index === selected) step.setAttribute("aria-current", "step");
    step.append(node("span", index < selected ? "✓" : failed && index === selected ? "!" : "·", "step-dot"),
                node("span", fullCopy(phase)));
    return step;
  }));

  const decision = element("decision-state");
  decision.textContent = copy(pending ? "needsReview" : "noReview");
  decision.dataset.active = pending > 0;
  renderFullCards(cards);
  const action = element("action");
  action.hidden = Boolean(cards.length) && !failed;
  action.dataset.state = failed ? "blocked" : "idle";
  element("action-title").textContent = failed ? copy("needsRetry") : stateLabel;
  element("action-detail").textContent = failed
    ? state.operation.error || jobs.filter((job) => job.error).map((job) => job.id + ": " + job.error).join(" · ")
    : copy(state.phase === "complete" ? "delivered" : "idle");
  element("action-subject").hidden = true;
  element("subject").textContent = "";
  element("action-button").hidden = !failed;
  element("action-button").textContent = copy("retry");
  element("action-button").dataset.action = "retry";

  renderSlices(state);
  if (!jobs.length) element("slices").append(node("p", fullCopy("pendingPlan"), "section-status empty-slices"));
  renderFullEvidence(state);
  renderArtifacts(state);
  renderEvents(events);
}
