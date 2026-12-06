/* 缫丝茧检台 · 纤度检定 */
(function () {
  const api = "/api/deniers";
  const title = "纤度检定";
  async function refresh() {
    const rows = await SR.get(api);
    SR.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await SR.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
  }
  function renderTargetView(view) {
    const curBox = document.getElementById("target-current-box");
    const shadowBox = document.getElementById("target-shadow-box");
    curBox.innerHTML = (view.current_targets || []).map((t) =>
      `<span class="chip ok">${t.kind}现行</span> <span>行 ${t.id} · ${t.brush_no} · 目标 ${t.target_denier} @ v${t.target_version}</span>`
    ).join("<br/>");
    const shadows = view.shadows || [];
    shadowBox.innerHTML = shadows.length
      ? '<p class="muted">影子目标（旁路账册，非现行）：</p>' + shadows.map((s) =>
          `<span class="chip warn">影子</span> <span>正式 ${s.shadow_official_target} (v${s.official_version}) · 意图 ${s.shadow_intended_target} (v${s.shadow_intended_version})</span>`
        ).join("<br/>")
      : '<p class="muted">无影子目标。</p>';
  }
  function bind() {
    SR.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((e) => SR.flash(e, true));
    document.getElementById("btn-target-view").onclick = async () => {
      const id = document.getElementById("target-view-id").value.trim();
      if (!id) return;
      try {
        const view = await SR.get(api + "/" + id + "/target-view");
        renderTargetView(view);
        document.getElementById("target-view-out").textContent = JSON.stringify(view, null, 2);
      } catch (ex) { SR.flash(ex, true); }
    };
    document.getElementById("action-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const fd = new FormData(e.target);
        const body = {};
        fd.forEach((v, k) => { body[k] = v; });
        await SR.post(api, body);
        SR.flash(title + "已写入", false);
        e.target.reset();
        await refresh();
      } catch (ex) { SR.flash(ex, true); }
    };
    document.getElementById("btn-cross").onclick = async () => {
      try {
        const ref = document.getElementById("cross-ref").value.trim();
        const out = await SR.get("/api/gate/snapshot?ref=" + encodeURIComponent(ref));
        document.getElementById("cross-out").textContent = JSON.stringify(out, null, 2);
        SR.renderReadiness(document.getElementById("readiness-box"), out.readiness);
      } catch (ex) { SR.flash(ex, true); }
    };
  }
  function start() {
    bind();
    setTimeout(async () => {
      try { await SR.boot(title); await refresh(); }
      catch (e) { SR.flash(e, true); }
    }, 50);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
