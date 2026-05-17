// =========================================================
// Consultant Portal
// Handles: ticket selection, report generation, download
// =========================================================

(function () {
    const ticketChecks = () => Array.from(document.querySelectorAll(".ticket-check"));
    const selectedCount = document.getElementById("selected-count");
    const generateBtn = document.getElementById("generate-report");
    const loadingCard = document.getElementById("report-loading");
    const loadingStep = document.getElementById("loading-step");
    const reportCard = document.getElementById("report-card");
    const reportBody = document.getElementById("report-body");
    const reportRunId = document.getElementById("report-run-id");
    const reportStatus = document.getElementById("report-status");
    const reportCharts = document.getElementById("report-charts");
    const downloadHtml = document.getElementById("download-html");
    const downloadPdf = document.getElementById("download-pdf");
    const chartInstances = new Map();
    const palette = ["#1f3a5f", "#2a9d8f", "#e9a23b", "#8a5cf6", "#d14d72", "#5f8d4e", "#667085", "#3f7cac"];

    const LOADING_STEPS = [
        "Consultando contexto de tickets en Supabase…",
        "Pasando el contexto al agente Watson Orchestrate…",
        "El agente está analizando causa raíz y plan de acción…",
        "Formateando el reporte final…",
    ];

    function updateCount() {
        const n = ticketChecks().filter(c => c.checked).length;
        selectedCount.textContent = `${n} seleccionado${n === 1 ? "" : "s"}`;
        generateBtn.disabled = n === 0;
    }

    ticketChecks().forEach(cb => cb.addEventListener("change", updateCount));
    updateCount();

    document.getElementById("select-all")?.addEventListener("click", () => {
        ticketChecks().forEach(c => (c.checked = true));
        updateCount();
    });
    document.getElementById("clear-all")?.addEventListener("click", () => {
        ticketChecks().forEach(c => (c.checked = false));
        updateCount();
    });

    let loadingTimer = null;
    function startLoading() {
        loadingCard.classList.remove("hidden");
        reportCard.classList.add("hidden");
        let i = 0;
        loadingStep.textContent = LOADING_STEPS[0];
        loadingTimer = setInterval(() => {
            i = (i + 1) % LOADING_STEPS.length;
            loadingStep.textContent = LOADING_STEPS[i];
        }, 2400);
    }
    function stopLoading() {
        loadingCard.classList.add("hidden");
        if (loadingTimer) { clearInterval(loadingTimer); loadingTimer = null; }
    }

    function countBy(items, key) {
        return items.reduce((acc, item) => {
            const value = item[key] || "Sin dato";
            acc[value] = (acc[value] || 0) + 1;
            return acc;
        }, {});
    }

    function selectedTicketData() {
        return ticketChecks()
            .filter(c => c.checked)
            .map(c => ({
                id: c.value,
                status: c.dataset.status,
                type: c.dataset.type,
                category: c.dataset.category,
                module: c.dataset.module,
            }));
    }

    function renderChart(canvasId, type, counts, options = {}) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;

        const labels = Object.keys(counts || {});
        const values = Object.values(counts || {});
        chartInstances.get(canvasId)?.destroy();
        if (!labels.length) return;

        if (typeof Chart === "undefined") {
            drawFallbackChart(canvas, type, labels, values, options);
            return;
        }

        const chart = new Chart(canvas, {
            type,
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: labels.map((_, i) => palette[i % palette.length]),
                    borderColor: "transparent",
                    borderWidth: 0,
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

    function drawFallbackChart(canvas, type, labels, values, options = {}) {
        const rect = canvas.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        const width = Math.max(260, Math.round(rect.width || 320));
        const height = Math.max(180, Math.round(rect.height || 200));
        canvas.width = Math.round(width * dpr);
        canvas.height = Math.round(height * dpr);

        const ctx = canvas.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, width, height);
        ctx.font = "12px -apple-system, Segoe UI, Arial, sans-serif";
        ctx.fillStyle = "#1d232b";

        const total = values.reduce((sum, value) => sum + Number(value || 0), 0);
        if (!total) return;

        if (type === "doughnut") {
            const cx = width / 2;
            const cy = Math.max(78, height / 2 - 8);
            const radius = Math.min(width, height) * 0.26;
            let start = -Math.PI / 2;

            values.forEach((value, index) => {
                const angle = (Number(value) / total) * Math.PI * 2;
                ctx.beginPath();
                ctx.moveTo(cx, cy);
                ctx.arc(cx, cy, radius, start, start + angle);
                ctx.closePath();
                ctx.fillStyle = palette[index % palette.length];
                ctx.fill();
                start += angle;
            });

            ctx.beginPath();
            ctx.fillStyle = "#ffffff";
            ctx.arc(cx, cy, radius * 0.55, 0, Math.PI * 2);
            ctx.fill();

            const legendY = height - 30;
            labels.forEach((label, index) => {
                const x = 18 + index * Math.floor(width / Math.max(labels.length, 1));
                ctx.fillStyle = palette[index % palette.length];
                ctx.fillRect(x, legendY, 12, 8);
                ctx.fillStyle = "#1d232b";
                ctx.fillText(`${label} (${values[index]})`, x + 18, legendY + 8);
            });
            return;
        }

        const max = Math.max(...values.map(Number), 1);
        const left = 88;
        const right = 18;
        const top = 18;
        const rowGap = 12;
        const rowHeight = Math.max(18, Math.min(28, (height - top - 18) / labels.length - rowGap));
        labels.forEach((label, index) => {
            const value = Number(values[index] || 0);
            const y = top + index * (rowHeight + rowGap);
            const barWidth = ((width - left - right) * value) / max;
            const shortLabel = label.length > 13 ? `${label.slice(0, 12)}…` : label;

            ctx.fillStyle = "#6b7280";
            ctx.fillText(shortLabel, 10, y + rowHeight - 4);
            ctx.fillStyle = palette[index % palette.length];
            ctx.fillRect(left, y, barWidth, rowHeight);
            ctx.fillStyle = "#1d232b";
            ctx.fillText(String(value), left + barWidth + 6, y + rowHeight - 4);
        });
    }

    function renderSelectedCharts(tickets) {
        if (!reportCharts || !tickets.length) return;
        reportCharts.classList.remove("hidden");
        renderChart("consultant-chart-status", "doughnut", countBy(tickets, "status"));
        renderChart("consultant-chart-type", "doughnut", countBy(tickets, "type"));
        renderChart("consultant-chart-category", "bar", countBy(tickets, "category"), { indexAxis: "y" });
        renderChart("consultant-chart-module", "bar", countBy(tickets, "module"), { indexAxis: "y" });
    }

    generateBtn.addEventListener("click", async () => {
        const tickets = selectedTicketData();
        const ids = tickets.map(t => t.id);
        if (!ids.length) return;

        startLoading();
        generateBtn.disabled = true;

        try {
            const response = await fetch("/api/report", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ intent: "consultant_report", ticket_ids: ids }),
            });
            if (!response.ok) {
                const detail = await response.text();
                throw new Error(`Error ${response.status}: ${detail}`);
            }
            const data = await response.json();

            reportBody.innerHTML = data.html || "<em>(reporte vacío)</em>";
            reportRunId.textContent = data.run_id || "-";
            reportStatus.textContent = data.status || "-";
            renderSelectedCharts(tickets);
            reportCard.classList.remove("hidden");
            reportCard.scrollIntoView({ behavior: "smooth", block: "start" });
        } catch (err) {
            reportBody.innerHTML = `<div class="alert alert-error">${err.message}</div>`;
            reportCharts?.classList.add("hidden");
            reportCard.classList.remove("hidden");
        } finally {
            stopLoading();
            updateCount();
        }
    });

    downloadHtml.addEventListener("click", () => downloadReportHtml());
    downloadPdf.addEventListener("click", () => window.print());

    function downloadReportHtml() {
        const user = window.__USER__ || {};
        const content = reportBody.innerHTML;
        const fullHtml = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
            <title>Reporte — ${user.display_name || ""}</title>
            <style>
              body { font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif; max-width: 860px; margin: 40px auto; padding: 0 24px; color: #1d232b; line-height: 1.55; }
              h1, h2, h3 { color: #1f3a5f; }
              h1 { border-bottom: 2px solid #e3e6eb; padding-bottom: 8px; }
              table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }
              th, td { border: 1px solid #e3e6eb; padding: 8px 10px; text-align: left; vertical-align: top; }
              th { background: #fafbfc; }
              code { background: #f1f3f6; padding: 1px 5px; border-radius: 4px; }
              hr { border: none; border-top: 1px solid #e3e6eb; }
            </style>
            </head><body>${content}</body></html>`;
        const blob = new Blob([fullHtml], { type: "text/html" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `reporte_${(user.display_name || "consultor").replace(/\s+/g, "_")}.html`;
        a.click();
        URL.revokeObjectURL(url);
    }
})();
