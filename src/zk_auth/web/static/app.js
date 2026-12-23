/* zk-auth Web 控制台逻辑（原生 JS，无框架、无外部 CDN）。 */
"use strict";

const PENDING = "待测";

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function pct(successes, n) {
  if (n == null || n === 0) return PENDING;
  const rate = successes / n;
  return (rate * 100).toFixed(1) + "%";
}

function truncate(value, head, tail) {
  const s = String(value);
  if (s.length <= head + tail) return s;
  return s.slice(0, head) + "…" + s.slice(-tail);
}

function fmtTime(ts) {
  if (ts == null) return PENDING;
  const d = new Date(ts * 1000);
  if (Number.isNaN(d.getTime())) return String(ts);
  return d.toLocaleString();
}

function shortCommit(commit) {
  if (!commit) return PENDING;
  return String(commit).slice(0, 8);
}

async function fetchJson(url) {
  const resp = await fetch(url, { headers: { Accept: "application/json" } });
  if (!resp.ok) throw new Error(url + " -> HTTP " + resp.status);
  return resp.json();
}

/* ------------------------------------------------------------------ */
/* 模式横幅                                                             */
/* ------------------------------------------------------------------ */

function renderBanner(report) {
  const banner = document.getElementById("mode-banner");
  if (report.mode === "experiment") {
    const flags = Object.entries(report.vulnerable_flags || {})
      .filter(([, v]) => v)
      .map(([k]) => k);
    banner.className = "banner";
    banner.textContent =
      "⚠ 实验脆弱模式已开启（" + flags.join(", ") +
      "）：仅供本地攻击验证，绝不可作为生产部署配置。";
  } else {
    banner.className = "banner hidden";
    banner.textContent = "";
  }
}

/* ------------------------------------------------------------------ */
/* 攻击摘要卡片                                                         */
/* ------------------------------------------------------------------ */

function buildRateRow(label, cls, successes, n) {
  const pctText = pct(successes, n);
  const width = n ? Math.max(0, Math.min(100, (successes / n) * 100)) : 0;
  const row = document.createElement("div");
  row.className = "rate-row";

  const lab = document.createElement("span");
  lab.className = "rate-label";
  lab.textContent = label;

  const bar = document.createElement("div");
  bar.className = "rate-bar";
  const fill = document.createElement("div");
  fill.className = "rate-fill " + cls;
  fill.style.width = width + "%";
  fill.setAttribute("aria-hidden", "true");
  bar.appendChild(fill);

  const val = document.createElement("span");
  val.className = "rate-value";
  val.textContent = pctText === PENDING ? PENDING : pctText;
  const num = document.createElement("span");
  num.className = "num";
  num.textContent = pctText === PENDING ? PENDING : successes + "/" + n + " ";
  val.prepend(num);

  row.appendChild(lab);
  row.appendChild(bar);
  row.appendChild(val);
  return row;
}

function renderAttackCard(attack, entries) {
  const vuln = entries.find((e) => e.mode === "vuln") || null;
  const fixed = entries.find((e) => e.mode === "fixed") || null;
  const label = (entries[0] && entries[0].label) || attack;

  const card = document.createElement("article");
  card.className = "attack-card";

  const h = document.createElement("h3");
  h.textContent = label;
  card.appendChild(h);

  if (!vuln && !fixed) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = PENDING;
    card.appendChild(empty);
    return card;
  }

  card.appendChild(buildRateRow("修复前", "vuln", vuln ? vuln.successes : null, vuln ? vuln.n : null));
  card.appendChild(buildRateRow("修复后", "fixed", fixed ? fixed.successes : null, fixed ? fixed.n : null));

  const meta = document.createElement("div");
  meta.className = "attack-meta";
  const ref = vuln || fixed;
  const n = ref ? ref.n : null;
  const seed = ref ? ref.seed : null;
  const commit = ref ? ref.commit : null;
  meta.textContent = "N=" + (n != null ? n : PENDING) +
    " · 种子 " + (seed != null ? seed : PENDING) +
    " · commit " + shortCommit(commit);
  card.appendChild(meta);

  return card;
}

function renderAttacks(results) {
  const grid = document.getElementById("attack-cards");
  grid.innerHTML = "";

  const grouped = {};
  results.forEach((r) => {
    (grouped[r.attack] = grouped[r.attack] || []).push(r);
  });

  const attackIds = ["a01_replay", "a02_parallel", "a03_predictable"];
  let hasAny = false;
  attackIds.forEach((id) => {
    const entries = grouped[id] || [];
    if (entries.length) hasAny = true;
    grid.appendChild(renderAttackCard(id, entries));
  });

  // 正常认证对照（单独展示固定模式 + 各脆弱开关下仍 100% 成功的说明）
  const normals = grouped["normal"] || [];
  const normalFixed = normals.find((e) => e.mode === "fixed") || null;
  if (normals.length) hasAny = true;
  const normalCard = document.createElement("article");
  normalCard.className = "attack-card";
  const nh = document.createElement("h3");
  nh.textContent = "正常认证对照";
  normalCard.appendChild(nh);
  if (normalFixed) {
    normalCard.appendChild(buildRateRow("正常认证", "fixed", normalFixed.successes, normalFixed.n));
    const nm = document.createElement("div");
    nm.className = "attack-meta";
    const sub = normals.filter((e) => e.mode !== "fixed").map((e) => e.mode);
    nm.textContent = "N=" + normalFixed.n +
      (sub.length ? " · 各脆弱开关（" + sub.join("、") + "）下仍 100% 成功" : "");
    normalCard.appendChild(nm);
  } else {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = PENDING;
    normalCard.appendChild(empty);
  }
  grid.appendChild(normalCard);

  if (!hasAny) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = PENDING + "（未找到 T-003 证据快照）";
    grid.appendChild(empty);
  }

  const commitEl = document.getElementById("snapshot-commit");
  const allCommits = results.filter((r) => r.commit).map((r) => r.commit);
  commitEl.textContent = allCommits.length ? shortCommit(allCommits[0]) : PENDING;
}

function renderSnapshotSource(source) {
  const el = document.getElementById("snapshot-source");
  if (source) {
    el.textContent = "数据来源：" + source.evidence_dir +
      "（由 summary JSON 聚合生成的只读快照）";
  } else {
    el.textContent = "未找到快照文件，攻击摘要显示“待测”。";
  }
}

/* ------------------------------------------------------------------ */
/* 性能摘要（T-006 只读快照）                                            */
/* ------------------------------------------------------------------ */

const PERF_LABELS = {
  register: "注册",
  auth_start: "认证开始",
  auth_verify: "验证",
  full_auth: "完整认证",
};

const PERF_MODE_LABELS = {
  fixed: "修复模式",
  replay: "重放脆弱",
  predictable: "可预测脆弱",
  client_reuse: "承诺复用脆弱",
};

function renderPerformance(perf) {
  const body = document.getElementById("perf-body");
  body.innerHTML = "";
  const results = (perf && perf.results) || [];
  if (!results.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = PENDING;
    body.appendChild(empty);
    return;
  }

  const table = document.createElement("table");
  table.className = "perf-table";
  const thead = document.createElement("thead");
  thead.innerHTML =
    "<tr><th>操作</th><th>模式</th><th>mean (ms)</th><th>median (ms)</th>" +
    "<th>p95 (ms)</th><th>p99 (ms)</th><th>吞吐 (rps)</th><th>CPU (s)</th><th>RSS 峰值 (kB)</th></tr>";
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  results.forEach((r) => {
    const tr = document.createElement("tr");
    const cells = [
      PERF_LABELS[r.operation] || r.operation,
      PERF_MODE_LABELS[r.mode] || r.mode,
      r.mean_ms, r.median_ms, r.p95_ms, r.p99_ms,
      r.throughput_rps, r.cpu_time_s, r.rss_peak_kb,
    ];
    cells.forEach((v) => {
      const td = document.createElement("td");
      td.textContent = v == null ? PENDING : String(v);
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  body.appendChild(table);

  const src = document.createElement("div");
  src.className = "source-note";
  const commit = perf.environment && perf.environment.commit;
  const n = results[0] ? results[0].n : null;
  const rounds = results[0] ? results[0].rounds : null;
  src.textContent =
    "数据来源：T-006 性能基准（commit " + shortCommit(commit) +
    "，每项 N=" + (n != null ? n : PENDING) +
    " × " + (rounds != null ? rounds : PENDING) + " 轮）";
  body.appendChild(src);
}

/* ------------------------------------------------------------------ */
/* 实时终端 / 会话                                                      */
/* ------------------------------------------------------------------ */

function renderTerminals(terminals) {
  const body = document.getElementById("terminals-body");
  const count = document.getElementById("terminal-count");
  count.textContent = terminals.length ? String(terminals.length) : "0";
  body.innerHTML = "";
  if (!terminals.length) {
    body.innerHTML = '<tr><td colspan="3" class="empty">' + PENDING + "</td></tr>";
    return;
  }
  terminals.forEach((t) => {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.textContent = t.terminal_id;
    const tdPk = document.createElement("td");
    tdPk.className = "mono";
    tdPk.title = t.public_key;
    tdPk.textContent = truncate(t.public_key, 12, 8);
    const tdAt = document.createElement("td");
    tdAt.textContent = fmtTime(t.created_at);
    tr.append(tdId, tdPk, tdAt);
    body.appendChild(tr);
  });
}

function renderSessions(sessions) {
  const body = document.getElementById("sessions-body");
  const count = document.getElementById("session-count");
  count.textContent = sessions.length ? String(sessions.length) : "0";
  body.innerHTML = "";
  if (!sessions.length) {
    body.innerHTML = '<tr><td colspan="4" class="empty">' + PENDING + "</td></tr>";
    return;
  }
  sessions.forEach((s) => {
    const tr = document.createElement("tr");
    const tdSid = document.createElement("td");
    tdSid.className = "mono";
    tdSid.title = s.session_id;
    tdSid.textContent = truncate(s.session_id, 8, 6);
    const tdTid = document.createElement("td");
    tdTid.textContent = s.terminal_id;
    const tdStatus = document.createElement("td");
    tdStatus.textContent = s.status;
    const tdExp = document.createElement("td");
    tdExp.textContent = fmtTime(s.expires_at);
    tr.append(tdSid, tdTid, tdStatus, tdExp);
    body.appendChild(tr);
  });
}

/* ------------------------------------------------------------------ */
/* 报文示例                                                             */
/* ------------------------------------------------------------------ */

function renderMessages(examples) {
  const wrap = document.getElementById("message-examples");
  wrap.innerHTML = "";
  if (!examples || !examples.length) {
    wrap.innerHTML = '<div class="empty">' + PENDING + "</div>";
    return;
  }
  examples.forEach((m) => {
    const box = document.createElement("article");
    box.className = "msg";

    const head = document.createElement("div");
    head.className = "msg-head";
    const chip = document.createElement("span");
    chip.className = "step-chip";
    chip.textContent = m.step;
    const title = document.createElement("h3");
    title.textContent = m.title;
    const method = document.createElement("span");
    method.className = "method";
    method.textContent = m.method + " " + m.path + " · " + m.direction;
    head.append(chip, title, method);
    box.appendChild(head);

    const bodyEl = document.createElement("div");
    bodyEl.className = "msg-body";
    const preReq = document.createElement("pre");
    preReq.textContent = "请求  " + JSON.stringify(m.request, null, 2);
    const preResp = document.createElement("pre");
    preResp.textContent = "响应  " + JSON.stringify(m.response, null, 2);
    bodyEl.append(preReq, preResp);

    if (m.fields && m.fields.length) {
      const tbl = document.createElement("table");
      tbl.className = "fields-table";
      const thead = document.createElement("thead");
      thead.innerHTML = "<tr><th>字段</th><th>可重放</th><th>说明</th></tr>";
      const tbody = document.createElement("tbody");
      m.fields.forEach((f) => {
        const tr = document.createElement("tr");
        const tdName = document.createElement("td");
        tdName.textContent = f.name;
        const tdRep = document.createElement("td");
        const tag = document.createElement("span");
        tag.className = f.replayable ? "tag pub" : "tag once";
        tag.textContent = f.replayable ? "可公开" : "一次性";
        tdRep.appendChild(tag);
        const tdNote = document.createElement("td");
        tdNote.textContent = f.note;
        tr.append(tdName, tdRep, tdNote);
        tbody.appendChild(tr);
      });
      tbl.append(thead, tbody);
      bodyEl.appendChild(tbl);
    }
    box.appendChild(bodyEl);
    wrap.appendChild(box);
  });
}

/* ------------------------------------------------------------------ */
/* 已知限制                                                             */
/* ------------------------------------------------------------------ */

const KNOWN_LIMITS = [
  "仅本地教学模拟，不代表分布式/生产部署；未启用 TLS。",
  "注册为“受控预置/管理员注册”，无私钥持有证明与真实身份审核。",
  "使用 RFC 5114 2048/256 标准群，不宣称生产级长期安全。",
  "性能数据属于 T-006，不在本控制台展示（T-004 未实现完整基准）。",
  "脆弱模式仅用于本地攻击验证，不能通过 Web UI 开关，也不作为默认部署配置。",
];

function renderLimits() {
  const ul = document.getElementById("limits-list");
  ul.innerHTML = "";
  KNOWN_LIMITS.forEach((t) => {
    const li = document.createElement("li");
    li.textContent = t;
    ul.appendChild(li);
  });
}

/* ------------------------------------------------------------------ */
/* 导出                                                                 */
/* ------------------------------------------------------------------ */

let lastReport = null;

function buildReportPayload() {
  const data = {
    title: "zk-auth 演示控制台报告",
    generated_at: lastReport ? lastReport.generated_at : new Date().toISOString(),
    mode: lastReport ? lastReport.mode : "unknown",
    vulnerable_flags: lastReport ? lastReport.vulnerable_flags : {},
    attack_results: lastReport ? lastReport.attack_results : [],
    snapshot_source: lastReport ? lastReport.snapshot_source : null,
  };
  return data;
}

function download(filename, text, mime) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function exportJson() {
  download("zk-auth-report.json", JSON.stringify(buildReportPayload(), null, 2), "application/json");
}

function exportHtml() {
  const payload = buildReportPayload();
  const rows = payload.attack_results
    .map((r) => "<tr><td>" + escapeHtml(r.label) + "</td><td>" + escapeHtml(r.mode) +
      "</td><td>" + r.n + "</td><td>" + r.successes + "</td><td>" + pct(r.successes, r.n) +
      "</td><td>" + shortCommit(r.commit) + "</td></tr>")
    .join("");
  const html = "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'><title>zk-auth 报告</title></head><body>" +
    "<h1>zk-auth 演示控制台报告</h1>" +
    "<p>生成时间：" + escapeHtml(payload.generated_at) + " · 模式：" + escapeHtml(payload.mode) + "</p>" +
    "<table border='1' cellspacing='0' cellpadding='6'><thead><tr>" +
    "<th>攻击</th><th>模式</th><th>样本量</th><th>成功数</th><th>成功率</th><th>commit</th></tr></thead><tbody>" +
    rows + "</tbody></table></body></html>";
  download("zk-auth-report.html", html, "text/html");
}

/* ------------------------------------------------------------------ */
/* 主流程                                                               */
/* ------------------------------------------------------------------ */

async function refresh() {
  const [report, terminalsData, sessionsData] = await Promise.all([
    fetchJson("/api/report"),
    fetchJson("/api/terminals"),
    fetchJson("/api/sessions"),
  ]);
  lastReport = report;
  renderBanner(report);
  renderAttacks(report.attack_results || []);
  renderSnapshotSource(report.snapshot_source);
  renderPerformance(report.performance || null);
  renderTerminals(terminalsData.terminals || []);
  renderSessions(sessionsData.sessions || []);
  renderMessages(report.message_examples || []);
  renderLimits();
}

function main() {
  document.getElementById("refresh-btn").addEventListener("click", () => {
    refresh().catch((err) => {
      console.error(err);
      document.getElementById("mode-banner").className = "banner";
      document.getElementById("mode-banner").textContent =
        "加载失败：" + err.message;
    });
  });
  document.getElementById("export-json").addEventListener("click", exportJson);
  document.getElementById("export-html").addEventListener("click", exportHtml);
  refresh().catch((err) => {
    console.error(err);
    document.getElementById("mode-banner").className = "banner";
    document.getElementById("mode-banner").textContent =
      "加载失败（服务未就绪？）：" + err.message;
  });
}

main();
