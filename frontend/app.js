/**
 * Financial Research Report Assistant - Frontend Logic
 * Handles i18n, form submission, WebSocket streaming, and report rendering.
 */

// ---------------------------------------------------------------------------
// i18n - Internationalization
// ---------------------------------------------------------------------------
const I18N = {
    zh: {
        title: "金融研报生成助手",
        subtitle: "AI 驱动的金融研报自动生成",
        status_idle: "空闲",
        status_running: "运行中",
        status_completed: "已完成",
        status_error: "错误",
        config_title: "研报配置",
        company_name: "公司名称",
        company_name_ph: "如：青岛啤酒",
        stock_code: "股票代码",
        stock_code_ph: "如：SH600600",
        analysis_years: "分析年份",
        analysis_years_ph: "如：2023,2024,2025",
        custom_query: "自定义查询（可选）",
        custom_query_ph: "使用自定义提示词覆盖默认查询...",
        start_research: "开始生成",
        stop: "停止",
        agent_activity: "Agent 活动",
        log_empty: "等待任务启动...",
        report_title: "研究报告",
        select_report: "选择报告...",
        download: "下载",
        report_empty: "报告将在生成完成后显示在此处。",
        report_generating: "正在生成报告...",
        report_not_found: "未找到报告文件，请查看 Agent 日志。",
        report_load_failed: "加载报告失败：",
        task_created: "任务已创建：",
        query_label: "查询：",
        task_completed: "任务成功完成！",
        task_failed: "任务失败。",
        task_stopped: "用户已停止任务。",
        starting_task: "正在启动研报任务...",
        connection_lost: "连接断开，正在轮询更新...",
        server_connected: "服务器已连接，可以开始。",
        server_disconnected: "无法连接到服务器。",
        create_failed: "创建任务失败。",
        request_failed: "请求失败：",
        enter_stock_code: "请输入股票代码。",
        prefix_system: "[系统]",
        prefix_agent: "[Agent]",
        prefix_tool: "[工具]",
        prefix_result: "[结果]",
        prefix_error: "[错误]",
    },
    en: {
        title: "Financial Research Report Assistant",
        subtitle: "AI-Driven Financial Research Report Generation",
        status_idle: "Idle",
        status_running: "Running",
        status_completed: "Completed",
        status_error: "Error",
        config_title: "Research Configuration",
        company_name: "Company Name",
        company_name_ph: "e.g. Qingdao Beer",
        stock_code: "Stock Code",
        stock_code_ph: "e.g. SH600600",
        analysis_years: "Analysis Years",
        analysis_years_ph: "e.g. 2023,2024,2025",
        custom_query: "Custom Query (optional)",
        custom_query_ph: "Override the default query with a custom prompt...",
        start_research: "Start Research",
        stop: "Stop",
        agent_activity: "Agent Activity",
        log_empty: "Waiting for task to start...",
        report_title: "Research Report",
        select_report: "Select report...",
        download: "Download",
        report_empty: "Report will appear here after generation completes.",
        report_generating: "Generating report...",
        report_not_found: "No report files found. Check agent logs for details.",
        report_load_failed: "Failed to load report: ",
        task_created: "Task created: ",
        query_label: "Query: ",
        task_completed: "Task completed successfully!",
        task_failed: "Task failed.",
        task_stopped: "Task stopped by user.",
        starting_task: "Starting research task...",
        connection_lost: "Connection lost. Polling for updates...",
        server_connected: "Server connected. Ready to start.",
        server_disconnected: "Cannot connect to server.",
        create_failed: "Failed to create task.",
        request_failed: "Request failed: ",
        enter_stock_code: "Please enter a stock code.",
        prefix_system: "[System]",
        prefix_agent: "[Agent]",
        prefix_tool: "[Tool]",
        prefix_result: "[Result]",
        prefix_error: "[Error]",
    },
};

let currentLang = localStorage.getItem("lang") || "zh";

function t(key) {
    return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
}

function applyI18n() {
    // Update text content
    document.querySelectorAll("[data-i18n]").forEach((el) => {
        el.textContent = t(el.getAttribute("data-i18n"));
    });
    // Update placeholders
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
        el.placeholder = t(el.getAttribute("data-i18n-ph"));
    });
    // Update html lang
    document.documentElement.lang = currentLang === "zh" ? "zh-CN" : "en";
    // Update active button
    document.querySelectorAll(".lang-btn").forEach((btn) => {
        btn.classList.toggle("active", btn.getAttribute("data-lang") === currentLang);
    });
}

function switchLang(lang) {
    currentLang = lang;
    localStorage.setItem("lang", lang);
    applyI18n();
}

// ---------------------------------------------------------------------------
// DOM elements
// ---------------------------------------------------------------------------
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const downloadBtn = document.getElementById("downloadBtn");
const progressLog = document.getElementById("progressLog");
const reportContent = document.getElementById("reportContent");
const reportSelector = document.getElementById("reportSelector");
const statusBadge = document.getElementById("statusBadge");

// State
let currentTaskId = null;
let ws = null;
let reports = [];

// ---------------------------------------------------------------------------
// UI helpers
// ---------------------------------------------------------------------------

function setStatus(state, textKey) {
    const dot = statusBadge.querySelector(".status-dot");
    const label = statusBadge.querySelector(".status-text");
    dot.className = "status-dot " + state;
    label.textContent = t(textKey);
}

function addLogEntry(type, text) {
    // Remove empty placeholder
    const empty = progressLog.querySelector(".log-empty");
    if (empty) empty.remove();

    const entry = document.createElement("div");
    entry.className = "log-entry " + type;

    const prefixKey = "prefix_" + type;
    const prefix = document.createElement("span");
    prefix.className = "log-prefix";
    prefix.textContent = t(prefixKey) || "[" + type + "]";

    const content = document.createElement("span");
    content.textContent = text;

    entry.appendChild(prefix);
    entry.appendChild(content);
    progressLog.appendChild(entry);
    progressLog.scrollTop = progressLog.scrollHeight;
}

function clearLog() {
    const emptyDiv = document.createElement("div");
    emptyDiv.className = "log-empty";
    emptyDiv.setAttribute("data-i18n", "log_empty");
    emptyDiv.textContent = t("log_empty");
    progressLog.innerHTML = "";
    progressLog.appendChild(emptyDiv);
}

// ---------------------------------------------------------------------------
// WebSocket message handling
// ---------------------------------------------------------------------------

function connectWebSocket(taskId) {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws/research/${taskId}`;

    ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        if (msg.type === "status") {
            if (msg.status === "completed") {
                setStatus("completed", "status_completed");
                addLogEntry("result", t("task_completed"));
                fetchReport(taskId);
            } else if (msg.status === "error") {
                setStatus("error", "status_error");
                addLogEntry("error", t("task_failed"));
            }
            return;
        }

        // Truncate long tool results for the log
        let displayText = msg.text;
        if (displayText && displayText.length > 300) {
            displayText = displayText.substring(0, 300) + "...";
        }

        addLogEntry(msg.type, displayText);
    };

    ws.onerror = () => {
        addLogEntry("error", t("connection_lost"));
        startPolling(taskId);
    };

    ws.onclose = () => {
        console.log("WebSocket closed");
    };
}

// Fallback polling if WebSocket fails
let pollInterval = null;

function startPolling(taskId) {
    if (pollInterval) clearInterval(pollInterval);
    let lastMsgCount = 0;

    pollInterval = setInterval(async () => {
        try {
            const resp = await fetch(`/api/research/${taskId}`);
            const data = await resp.json();

            const newMessages = data.messages || [];
            for (let i = lastMsgCount; i < newMessages.length; i++) {
                const msg = newMessages[i];
                let text = msg.text;
                if (text && text.length > 300) text = text.substring(0, 300) + "...";
                addLogEntry(msg.type, text);
            }
            lastMsgCount = newMessages.length;

            if (data.status === "completed") {
                setStatus("completed", "status_completed");
                addLogEntry("result", t("task_completed"));
                fetchReport(taskId);
                clearInterval(pollInterval);
            } else if (data.status === "error") {
                setStatus("error", "status_error");
                addLogEntry("error", data.error || t("task_failed"));
                clearInterval(pollInterval);
            }
        } catch (e) {
            console.error("Polling error:", e);
        }
    }, 2000);
}

// ---------------------------------------------------------------------------
// API calls
// ---------------------------------------------------------------------------

async function startResearch() {
    const companyName = document.getElementById("companyName").value.trim();
    const stockCode = document.getElementById("stockCode").value.trim();
    const analysisYears = document.getElementById("analysisYears").value.trim();
    const customQuery = document.getElementById("customQuery").value.trim();

    if (!stockCode) {
        alert(t("enter_stock_code"));
        return;
    }

    // Update UI
    startBtn.disabled = true;
    stopBtn.disabled = false;
    setStatus("running", "status_running");
    clearLog();
    reportContent.innerHTML = '<div class="report-empty">' + t("report_generating") + '</div>';
    reportSelector.disabled = true;
    reportSelector.innerHTML = '<option value="">' + t("select_report") + '</option>';
    downloadBtn.disabled = true;
    reports = [];

    addLogEntry("system", t("starting_task"));

    try {
        const resp = await fetch("/api/research", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                company_name: companyName,
                stock_code: stockCode,
                analysis_years: analysisYears,
                custom_query: customQuery || null,
            }),
        });

        const data = await resp.json();

        if (data.task_id) {
            currentTaskId = data.task_id;
            addLogEntry("system", t("task_created") + data.task_id);
            addLogEntry("system", t("query_label") + data.query);
            connectWebSocket(data.task_id);
        } else {
            addLogEntry("error", t("create_failed"));
            setStatus("error", "status_error");
        }
    } catch (e) {
        addLogEntry("error", t("request_failed") + e.message);
        setStatus("error", "status_error");
        startBtn.disabled = false;
        stopBtn.disabled = true;
    }
}

async function fetchReport(taskId) {
    try {
        const resp = await fetch(`/api/research/${taskId}/report`);
        const data = await resp.json();

        if (data.reports && data.reports.length > 0) {
            reports = data.reports;
            reportSelector.innerHTML = "";
            reports.forEach((r, i) => {
                const opt = document.createElement("option");
                opt.value = i;
                opt.textContent = r.filename;
                reportSelector.appendChild(opt);
            });
            reportSelector.disabled = false;
            downloadBtn.disabled = false;
            renderReport(0);
        } else {
            reportContent.innerHTML = '<div class="report-empty">' + t("report_not_found") + '</div>';
        }
    } catch (e) {
        reportContent.innerHTML = '<div class="report-empty">' + t("report_load_failed") + e.message + '</div>';
    }
}

function renderReport(index) {
    if (!reports[index]) return;
    const content = reports[index].content;
    reportContent.innerHTML = marked.parse(content);
}

function downloadReport() {
    const index = reportSelector.value;
    if (!reports[index]) return;
    const blob = new Blob([reports[index].content], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = reports[index].filename;
    a.click();
    URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------------------
// Event listeners
// ---------------------------------------------------------------------------

startBtn.addEventListener("click", startResearch);

stopBtn.addEventListener("click", () => {
    if (ws) ws.close();
    if (pollInterval) clearInterval(pollInterval);
    setStatus("idle", "status_idle");
    startBtn.disabled = false;
    stopBtn.disabled = true;
    addLogEntry("system", t("task_stopped"));
});

reportSelector.addEventListener("change", (e) => {
    renderReport(parseInt(e.target.value));
});

downloadBtn.addEventListener("click", downloadReport);

// Language switcher
document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
        switchLang(btn.getAttribute("data-lang"));
    });
});

// ---------------------------------------------------------------------------
// Initialize
// ---------------------------------------------------------------------------

// Apply saved language on load
applyI18n();

// Check server health
fetch("/api/health")
    .then((r) => r.json())
    .then((data) => {
        if (data.status === "ok") {
            addLogEntry("system", t("server_connected"));
        }
    })
    .catch(() => {
        addLogEntry("error", t("server_disconnected"));
    });
