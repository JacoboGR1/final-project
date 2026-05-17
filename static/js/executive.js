// =========================================================
// Executive Dashboard
// Charts + executive report generation
// =========================================================

(function () {
    const stats = window.__STATS__ || {};
    const chartInstances = new Map();

    // ---- Chart palette (neutral, professional) ----
    const palette = ["#1f3a5f", "#2a9d8f", "#e9a23b", "#8a5cf6", "#d14d72", "#5f8d4e", "#667085", "#3f7cac"];

    function makeChart(canvasId, type, labels, values, options = {}) {
        const el = document.getElementById(canvasId);
        if (!el) return;
        if (typeof Chart === "undefined") {
            console.warn("Chart.js no cargó; se omiten las gráficas.");
            return;
        }

        const cleanLabels = Array.isArray(labels) ? labels : [];
        const cleanValues = Array.isArray(values) ? values : [];
        if (!cleanLabels.length || !cleanValues.length) {
            el.closest(".chart-card")?.classList.add("chart-empty");
            return;
        }

        chartInstances.get(canvasId)?.destroy();
        const chart = new Chart(el, {
            type,
            data: {
                labels: cleanLabels,
                datasets: [{
                    data: cleanValues,
                    backgroundColor: cleanLabels.map((_, i) => palette[i % palette.length]),
                    borderColor: type === "line" ? "#1f3a5f" : "transparent",
                    borderWidth: type === "line" ? 2 : 0,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                resizeDelay: 120,
                animation: false,
                plugins: {
                    legend: {
                        display: type !== "bar",
                        position: "bottom",
                        labels: { font: { size: 11 } },
                    },
                },
                scales: type === "bar" ? {
                    y: { beginAtZero: true, ticks: { precision: 0 } },
                } : {},
                ...options,
            },
        });
        chartInstances.set(canvasId, chart);
    }

    // status (donut)
    makeChart(
        "chart-status", "doughnut",
        Object.keys(stats.by_status || {}),
        Object.values(stats.by_status || {})
    );

    // type
    makeChart(
        "chart-type", "doughnut",
        Object.keys(stats.by_type || {}),
        Object.values(stats.by_type || {})
    );

    // category (horizontal bar via plain bar)
    const cats = stats.by_category || {};
    makeChart("chart-category", "bar", Object.keys(cats), Object.values(cats), {
        indexAxis: "y",
    });

    // responsable
    const resp = stats.by_responsable || {};
    makeChart("chart-responsable", "bar", Object.keys(resp), Object.values(resp), {
        indexAxis: "y",
    });

    // ===================== Executive report =====================

    const genBtn = document.getElementById("generate-exec-report");
    const loading = document.getElementById("exec-report-loading");
    const card = document.getElementById("exec-report-card");
    const body = document.getElementById("exec-report-body");
    const runIdEl = document.getElementById("exec-run-id");
    const statusEl = document.getElementById("exec-status");

    genBtn?.addEventListener("click", async () => {
        loading.classList.remove("hidden");
        card.classList.add("hidden");
        genBtn.disabled = true;
        try {
            const r = await fetch("/api/report", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ intent: "executive_report", ticket_ids: [] }),
            });
            if (!r.ok) throw new Error(`Error ${r.status}: ${await r.text()}`);
            const data = await r.json();
            body.innerHTML = data.html || "<em>(reporte vacío)</em>";
            runIdEl.textContent = data.run_id || "-";
            statusEl.textContent = data.status || "-";
            card.classList.remove("hidden");
            card.scrollIntoView({ behavior: "smooth", block: "start" });
        } catch (err) {
            body.innerHTML = `<div class="alert alert-error">${err.message}</div>`;
            card.classList.remove("hidden");
        } finally {
            loading.classList.add("hidden");
            genBtn.disabled = false;
        }
    });

    document.getElementById("exec-download-html")?.addEventListener("click", () => {
        const content = body.innerHTML;
        const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Reporte Ejecutivo</title>
            <style>body{font-family:-apple-system,"Segoe UI",Roboto,Arial,sans-serif;max-width:860px;margin:40px auto;padding:0 24px;color:#1d232b;line-height:1.55}
            h1,h2,h3{color:#1f3a5f}h1{border-bottom:2px solid #e3e6eb;padding-bottom:8px}
            table{width:100%;border-collapse:collapse;margin:12px 0;font-size:13px}
            th,td{border:1px solid #e3e6eb;padding:8px 10px;text-align:left;vertical-align:top}
            th{background:#fafbfc}</style></head><body>${content}</body></html>`;
        const blob = new Blob([html], { type: "text/html" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "reporte_ejecutivo.html";
        a.click();
        URL.revokeObjectURL(url);
    });

    document.getElementById("exec-download-pdf")?.addEventListener("click", () => window.print());
})();
