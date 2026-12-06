/* 缫丝茧检台 · 索绪台 */
(function () {
  const api = "/api/brushings";
  const title = "索绪台";
  async function refresh() {
    const rows = await SR.get(api);
    // 列表停旧值：只显示正式目标，影子不入列表。
    SR.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "brush_no", "target_denier", "target_version", "status", "note"]);
    const sum = await SR.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
  }
  function bind() {
    SR.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((e) => SR.flash(e, true));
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
    document.getElementById("target-form").onsubmit = async (e) => {      e.preventDefault();
      const fd = new FormData(e.target);
      const raw = {};
      fd.forEach((v, k) => { raw[k] = v; });
      const box = document.getElementById("target-conflict-box");
      SR.renderConflict(box, null);
      try {
        const res = await SR.post(api + "/" + raw.id + "/target", {
          target_denier: raw.target_denier,
          version: raw.version,
          route: raw.route || "甲"
        });
        SR.flash("目标已升正 v" + res.item.target_version, false);
        e.target.reset();
        await refresh();
      } catch (ex) {
        if (ex.payload && ex.payload.conflict) SR.renderConflict(box, ex.payload);
        else SR.renderConflict(box, { reason: ex.message });
        SR.flash("目标改写被拒：" + ex.message, true);
        await refresh();
      }
    };
    document.getElementById("btn-review").onclick = async () => {
      const id = document.getElementById("review-id").value.trim();
      try {
        if (!id) return;
        const out = await SR.get(api + "/" + id + "/target-review");
        document.getElementById("review-out").textContent = JSON.stringify(out, null, 2);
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
