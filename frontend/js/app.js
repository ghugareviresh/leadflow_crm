
/* =========================================================
   LEADFLOW CRM - COMPLETE FRONTEND JAVASCRIPT
   API: FastAPI
   Theme: White and Blue

   UPDATED:
   1. Role-specific dashboard (Admin / Sales Agent)
   2. Correct lead and conversion calculations
   3. Correct lead status distribution
   4. Salesperson financial tracker
   5. Assigned Agent names in Leads
   6. Agent names in Commissions
   7. Agent Management event handlers
   8. Agent-wise Performance Reports
   9. Report PDF download
   10. Searchable Deposit Lead Autocomplete
========================================================= */

const API = "";
const TOKEN_KEY = "leadflow_access_token";

let currentUser = null;
let currentPage = "overview";
let dashboardData = {};
let leadStatusData = [];
let depositSearchLeads = [];
let originalDashboardHTML = null;

window.agentReportRows = [];


/* =========================================================
   HELPERS
========================================================= */

const $ = id => document.getElementById(id);

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function getToken() {
    return localStorage.getItem(TOKEN_KEY);
}

function money(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(Number(value) || 0);
}

function formatDate(value) {
    if (!value) return "-";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "-";

    return date.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    });
}

function showToast(message, type = "success") {
    const toast = $("toast");

    if (!toast) return;

    toast.textContent = message;
    toast.className = `toast show ${type}`;

    clearTimeout(showToast.timer);

    showToast.timer = setTimeout(() => {
        toast.className = "toast";
    }, 3500);
}

function setConnection(connected) {
    const status = $("connectionStatus");

    if (!status) return;

    status.innerHTML = connected
        ? '<span class="status-dot"></span><span>Connected</span>'
        : '<span class="status-dot"></span><span>Not connected</span>';

    status.classList.toggle("connected", connected);
}

function getRole() {
    return String(
        currentUser?.role ||
        currentUser?.user_role ||
        ""
    ).toLowerCase();
}

function isAdmin() {
    return getRole() === "admin";
}

function isSalesUser() {
    return !isAdmin();
}

function getDisplayName() {
    return currentUser?.full_name ||
        currentUser?.name ||
        currentUser?.username ||
        currentUser?.email ||
        "User";
}

function extractList(data) {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.items)) return data.items;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.leads)) return data.leads;
    if (Array.isArray(data?.deposits)) return data.deposits;

    return [];
}

function getNumber(object, keys, fallback = 0) {
    for (const key of keys) {
        const value = object?.[key];

        if (value !== undefined && value !== null && value !== "") {
            const number = Number(value);

            if (Number.isFinite(number)) {
                return Math.max(0, number);
            }
        }
    }

    return fallback;
}

function getCorrectLeadCounts(totalLeads, convertedLeads) {
    const total = Math.max(0, Number(totalLeads) || 0);
    const converted = Math.max(0, Number(convertedLeads) || 0);

    return {
        total: Math.max(total, converted),
        converted
    };
}

function getConversionRate(totalLeads, convertedLeads) {
    const counts = getCorrectLeadCounts(
        totalLeads,
        convertedLeads
    );

    return counts.total
        ? (counts.converted / counts.total) * 100
        : 0;
}

function getAssignedAgentName(lead) {
    const name =
        lead?.assigned_agent_name ||
        lead?.assigned_agent ||
        lead?.agent_name ||
        lead?.assigned_agent_full_name ||
        lead?.assigned_user_name;

    if (name) return String(name);

    if (
        lead?.assigned_to !== null &&
        lead?.assigned_to !== undefined
    ) {
        return `Agent #${lead.assigned_to}`;
    }

    return "Unassigned";
}

function getLeadStatus(lead) {
    return String(lead?.status || "unknown").toLowerCase();
}

function normalizeLeadStatuses(data) {
    let source = data;

    if (data?.statuses) source = data.statuses;
    else if (data?.data) source = data.data;

    if (Array.isArray(source)) {
        return source.map(item => ({
            status: String(
                item.status || item.name || "unknown"
            ).toLowerCase(),
            count: Math.max(
                0,
                Number(item.count ?? item.total ?? 0)
            )
        }));
    }

    if (source && typeof source === "object") {
        return [
            "new",
            "contacted",
            "qualified",
            "converted",
            "lost"
        ].map(status => ({
            status,
            count: Math.max(0, Number(source[status] || 0))
        }));
    }

    return [];
}

function calculateLeadStatuses(leads) {
    const statuses = {
        new: 0,
        contacted: 0,
        qualified: 0,
        converted: 0,
        lost: 0
    };

    (leads || []).forEach(lead => {
        const status = getLeadStatus(lead);

        if (Object.prototype.hasOwnProperty.call(statuses, status)) {
            statuses[status]++;
        }
    });

    return Object.entries(statuses).map(([status, count]) => ({
        status,
        count
    }));
}


/* =========================================================
   API REQUEST
========================================================= */

async function apiRequest(endpoint, options = {}) {
    const headers = {
        ...(options.headers || {})
    };

    const token = getToken();

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    if (
        options.body &&
        !(options.body instanceof FormData) &&
        !(options.body instanceof URLSearchParams)
    ) {
        headers["Content-Type"] = "application/json";
    }

    let response;

    try {
        response = await fetch(API + endpoint, {
            ...options,
            headers
        });
    } catch (error) {
        throw new Error(
            "Cannot connect to the server. Check that FastAPI is running."
        );
    }

    if (response.status === 204) return null;

    const raw = await response.text();

    let result = {};

    try {
        result = raw ? JSON.parse(raw) : {};
    } catch {
        result = { detail: raw };
    }

    if (!response.ok) {
        if (response.status === 401) {
            localStorage.removeItem(TOKEN_KEY);
        }

        const message =
            result.detail ||
            result.message ||
            `Request failed (${response.status})`;

        throw new Error(
            typeof message === "string"
                ? message
                : JSON.stringify(message)
        );
    }

    return result;
}


/* =========================================================
   USER INTERFACE
========================================================= */

function setUserInterface(user) {
    currentUser = user;

    updateRoleNavigation();

    const name = getDisplayName();
    const role = getRole();

    const initials = name
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map(part => part[0])
        .join("")
        .toUpperCase();

    if ($("profileAvatar")) $("profileAvatar").textContent = initials;
    if ($("profileName")) $("profileName").textContent = name;
    if ($("profileRole")) $("profileRole").textContent = role || "User";

    if ($("topAvatar")) $("topAvatar").textContent = initials;
    if ($("topUserName")) $("topUserName").textContent = name;

    if ($("connectBtn")) {
        $("connectBtn").textContent = "Refresh workspace";
    }

    if ($("loginOpenBtn")) {
        $("loginOpenBtn").style.display = "none";
    }

    setConnection(true);

    if ($("welcomeTitle")) {
        $("welcomeTitle").innerHTML =
            `Welcome back,<br><span>${escapeHTML(name.split(" ")[0])}.</span>`;
    }

    if ($("welcomeSubtitle")) {
        $("welcomeSubtitle").textContent =
            "Your sales workspace is connected. Here is your latest business performance.";
    }

    if ($("dataNote")) {
        $("dataNote").textContent = "Live data from your CRM";
    }

    if ($("todayLabel")) {
        $("todayLabel").textContent =
            new Date().toLocaleDateString("en-IN", {
                weekday: "long",
                day: "2-digit",
                month: "long",
                year: "numeric"
            });
    }
}

function resetDashboard() {
    currentUser = null;
    dashboardData = {};
    leadStatusData = [];
    depositSearchLeads = [];
    window.agentReportRows = [];

    [
        "totalLeads",
        "convertedLeads",
        "confirmedDeposits",
        "totalCommission",
        "pipelineTotal",
        "confirmedAmount",
        "pendingDeposits",
        "rejectedDeposits"
    ].forEach(id => {
        if ($(id)) $(id).textContent = "—";
    });

    if ($("profileAvatar")) $("profileAvatar").textContent = "?";
    if ($("profileName")) $("profileName").textContent = "Not signed in";
    if ($("profileRole")) $("profileRole").textContent = "Connect your account";

    if ($("topAvatar")) $("topAvatar").textContent = "?";
    if ($("topUserName")) $("topUserName").textContent = "Sign in";

    if ($("connectBtn")) $("connectBtn").textContent = "Connect account";

    if ($("loginOpenBtn")) {
        $("loginOpenBtn").style.display = "";
    }

    if ($("welcomeTitle")) {
        $("welcomeTitle").innerHTML = "Make your next<br>move <span>count.</span>";
    }

    if ($("welcomeSubtitle")) {
        $("welcomeSubtitle").textContent =
            "Your leads, deposits and commissions. One connected view of your business.";
    }

    if ($("dataNote")) {
        $("dataNote").textContent = "Sign in to load live business data";
    }

    if ($("pipelineBars")) {
        $("pipelineBars").innerHTML =
            '<div class="empty-state">Sign in to visualize your lead pipeline.</div>';
    }

    if ($("radarInsight")) {
        $("radarInsight").textContent =
            "Your sales intelligence will appear here once your account is connected.";
    }

    if ($("radarStatus")) {
        $("radarStatus").textContent = "AWAITING LIVE DATA";
    }

    setConnection(false);
}


/* =========================================================
   LOGIN / LOGOUT
========================================================= */

function openLoginModal() {
    const modal = $("loginModal");

    if (!modal) {
        console.error("openLoginModal: #loginModal not found.");
        return;
    }

    modal.classList.add("show");
    modal.setAttribute("aria-hidden", "false");

    setTimeout(() => $("email")?.focus(), 100);
}

function closeLoginModal() {
    const modal = $("loginModal");

    if (!modal) return;

    modal.classList.remove("show");
    modal.setAttribute("aria-hidden", "true");
}

async function login(event) {
    event?.preventDefault();

    const email = $("email")?.value.trim();
    const password = $("password")?.value;

    const errorBox = $("loginError");
    const submitButton = $("loginSubmit");

    if (errorBox) errorBox.textContent = "";

    if (!email || !password) {
        if (errorBox) {
            errorBox.textContent = "Enter your email and password.";
        }
        return;
    }

    if (submitButton) {
        submitButton.disabled = true;
        submitButton.textContent = "Signing in...";
    }

    try {
        const formData = new URLSearchParams();

        formData.append("username", email);
        formData.append("password", password);

        const response = await fetch(API + "/auth/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData
        });

        let data = {};

        try {
            data = await response.json();
        } catch {
            throw new Error("The server returned an invalid login response.");
        }

        if (!response.ok) {
            throw new Error(data.detail || "Invalid email or password.");
        }

        if (!data.access_token) {
            throw new Error("Login response did not contain an access token.");
        }

        localStorage.setItem(TOKEN_KEY, data.access_token);

        await restoreSession();

        if (!currentUser) {
            throw new Error("Login succeeded, but the user session could not be loaded.");
        }

        closeLoginModal();

        $("loginForm")?.reset();

        showToast("Welcome to LeadFlow CRM!");

    } catch (error) {
        if (errorBox) errorBox.textContent = error.message;
    } finally {
        if (submitButton) {
            submitButton.disabled = false;
            submitButton.innerHTML = 'Sign in <span>↗</span>';
        }
    }
}

async function restoreSession() {
    if (!getToken()) {
        resetDashboard();
        return;
    }

    try {
        const user = await apiRequest("/auth/me");

        setUserInterface(user);

        await loadDashboard();

    } catch (error) {
        localStorage.removeItem(TOKEN_KEY);
        resetDashboard();

        console.error("Session restoration failed:", error);
    }
}

function logout() {
    localStorage.removeItem(TOKEN_KEY);

    resetDashboard();
    closeLoginModal();

    currentPage = "overview";

    setActiveNavigation("overview");

    showToast("You have been signed out.");
}


/* =========================================================
   DASHBOARD - ROLE SPECIFIC
========================================================= */

async function loadDashboard() {
    if (!getToken() || !currentUser) return;

    try {
        if (isAdmin()) {
            await loadAdminDashboard();
        } else {
            await loadSalesDashboard();
        }
    } catch (error) {
        console.error("Dashboard loading error:", error);
        showToast(error.message, "error");
    }
}


/* =========================================================
   ADMIN DASHBOARD
========================================================= */

async function loadAdminDashboard() {
    const [dashboard, statuses] = await Promise.all([
        apiRequest("/reports/dashboard"),
        apiRequest("/reports/lead-status")
    ]);

    dashboardData = dashboard || {};
    leadStatusData = normalizeLeadStatuses(statuses);

    renderDashboard(dashboardData);
    renderPipeline(leadStatusData);
    updateRevenueRadar(dashboardData);
}


/* =========================================================
   SALESPERSON DASHBOARD
========================================================= */

async function loadSalesDashboard() {
    const agentId = Number(currentUser?.id);

    if (!agentId) {
        throw new Error("Unable to identify the logged-in salesperson.");
    }

    /*
       Do not use the overall admin dashboard endpoint for a
       salesperson. Fetch their own agent report instead.
    */

    const report = await apiRequest(
        `/reports/agents/${agentId}`
    );

    let leads = [];
    let deposits = [];
    let commissions = [];

    /*
       Fetch accessible records. These endpoints should return
       records allowed for the currently authenticated user.
    */

    const results = await Promise.allSettled([
        apiRequest("/leads/?skip=0&limit=100"),
        apiRequest("/deposits/?skip=0&limit=100"),
        apiRequest("/commissions/?skip=0&limit=100")
    ]);

    if (results[0].status === "fulfilled") {
        leads = extractList(results[0].value);
    }

    if (results[1].status === "fulfilled") {
        deposits = extractList(results[1].value);
    }

    if (results[2].status === "fulfilled") {
        commissions = extractList(results[2].value);
    }

    const leadCounts = getCorrectLeadCounts(
        getNumber(report, [
            "leads_assigned",
            "total_leads",
            "leads",
            "total"
        ], leads.length),
        getNumber(report, [
            "converted_leads",
            "converted"
        ], leads.filter(lead =>
            getLeadStatus(lead) === "converted"
        ).length)
    );

    /*
       Use the agent report as the main source for report metrics.
       Use accessible records as fallback when fields are missing.
    */

    const depositCounts = {
        confirmed: deposits.filter(item =>
            String(item.status || item.deposit_status || "").toLowerCase() === "confirmed"
        ).length,

        pending: deposits.filter(item =>
            String(item.status || item.deposit_status || "").toLowerCase() === "pending"
        ).length,

        rejected: deposits.filter(item =>
            String(item.status || item.deposit_status || "").toLowerCase() === "rejected"
        ).length
    };

    const calculatedConfirmedAmount = deposits
        .filter(item =>
            String(item.status || item.deposit_status || "").toLowerCase() === "confirmed"
        )
        .reduce((sum, item) => sum + Number(item.amount || 0), 0);

    const calculatedCommission = commissions.reduce(
        (sum, item) => sum + Number(item.commission_amount || 0),
        0
    );

    const data = {
        total_leads: leadCounts.total,
        converted_leads: leadCounts.converted,

        confirmed_deposits: getNumber(report, [
            "confirmed_deposits",
            "total_confirmed_deposits"
        ], depositCounts.confirmed),

        pending_deposits: getNumber(report, [
            "pending_deposits",
            "total_pending_deposits"
        ], depositCounts.pending),

        rejected_deposits: getNumber(report, [
            "rejected_deposits",
            "total_rejected_deposits"
        ], depositCounts.rejected),

        confirmed_deposit_amount: getNumber(report, [
            "confirmed_deposit_amount",
            "total_revenue",
            "revenue",
            "confirmed_amount"
        ], calculatedConfirmedAmount),

        total_commission: getNumber(report, [
            "total_commission",
            "commission"
        ], calculatedCommission)
    };

    dashboardData = data;

    /*
       Calculate status distribution from accessible salesperson
       leads. This prevents displaying another user's pipeline.
    */

    leadStatusData = calculateLeadStatuses(leads);

    renderDashboard(data);
    renderPipeline(leadStatusData);
    updateRevenueRadar(data);
}


/* =========================================================
   DASHBOARD RENDERING
========================================================= */

function renderDashboard(data) {
    const setText = (id, value) => {
        if ($(id)) $(id).textContent = value;
    };

    const leadCounts = getCorrectLeadCounts(
        data.total_leads ?? data.leads ?? 0,
        data.converted_leads ?? data.converted ?? 0
    );

    setText("totalLeads", leadCounts.total);
    setText("convertedLeads", leadCounts.converted);

    setText(
        "confirmedDeposits",
        getNumber(data, ["confirmed_deposits"])
    );

    setText(
        "totalCommission",
        money(data.total_commission)
    );

    setText("pipelineTotal", leadCounts.total);

    setText(
        "confirmedAmount",
        money(data.confirmed_deposit_amount)
    );

    setText(
        "pendingDeposits",
        getNumber(data, ["pending_deposits"])
    );

    setText(
        "rejectedDeposits",
        getNumber(data, ["rejected_deposits"])
    );
}


/* =========================================================
   PIPELINE
========================================================= */

function renderPipeline(statuses) {
    const container = $("pipelineBars");

    if (!container) return;

    if (!statuses || !statuses.length) {
        container.innerHTML =
            '<div class="empty-state">No lead pipeline data available.</div>';
        return;
    }

    const colors = {
        new: "#8db9f4",
        contacted: "#5796eb",
        qualified: "#3279d7",
        converted: "#1769e0",
        lost: "#a8b8cc"
    };

    const rows = statuses.map(item => ({
        status: String(item.status || "unknown").toLowerCase(),
        count: Math.max(0, Number(item.count || 0))
    }));

    const max = Math.max(1, ...rows.map(row => row.count));

    container.innerHTML = rows.map(row => {
        const width = (row.count / max) * 100;

        return `
            <div class="pipeline-row">
                <div class="pipeline-row-heading">
                    <span>${escapeHTML(row.status.replaceAll("_", " "))}</span>
                    <strong>${row.count}</strong>
                </div>

                <div class="pipeline-track">
                    <div class="pipeline-fill"
                         style="width:${width}%;background:${colors[row.status] || "#1769e0"}">
                    </div>
                </div>
            </div>
        `;
    }).join("");
}


/* =========================================================
   REVENUE RADAR
========================================================= */

function updateRevenueRadar(data) {
    if ($("radarInsight")) {
        const counts = getCorrectLeadCounts(
            data.total_leads ?? data.leads ?? 0,
            data.converted_leads ?? data.converted ?? 0
        );

        if (!counts.total) {
            $("radarInsight").textContent =
                "Your revenue intelligence is ready. Start adding leads to reveal your sales performance.";
        } else {
            const conversion = getConversionRate(
                counts.total,
                counts.converted
            ).toFixed(1);

            const pending = Number(data.pending_deposits || 0);

            $("radarInsight").textContent =
                `${conversion}% of your leads are converted. You currently have ${pending} pending deposits to review.`;
        }
    }

    if ($("radarStatus")) {
        $("radarStatus").textContent = "LIVE DATA CONNECTED";
    }
}


/* =========================================================
   MODULE STYLES
========================================================= */

function addModuleStyles() {
    if ($("moduleStyles")) return;

    const style = document.createElement("style");
    style.id = "moduleStyles";

    style.textContent = `
        .module-page {
            padding:28px 0 50px;
            color:#15365f;
        }

        .module-heading {
            display:flex;
            justify-content:space-between;
            align-items:center;
            gap:16px;
            flex-wrap:wrap;
            margin-bottom:24px;
        }

        .module-heading h1 {
            font-size:30px;
            margin:6px 0;
            color:#103b75;
        }

        .module-heading p {
            color:#64748b;
            margin:0;
        }

        .module-kicker {
            color:#1769e0;
            font-size:11px;
            font-weight:800;
            letter-spacing:1.5px;
        }

        .module-button {
            border:0;
            border-radius:9px;
            background:#1769e0;
            color:white;
            padding:11px 17px;
            cursor:pointer;
            font-weight:700;
        }

        .module-button:hover,
        .primary-btn:hover {
            background:#1056c0;
        }

        .module-button.secondary {
            background:#edf4ff;
            color:#1769e0;
            border:1px solid #c9dcf7;
        }

        .module-panel {
            background:#fff;
            border:1px solid #e1eaf6;
            border-radius:14px;
            padding:20px;
            margin-bottom:20px;
            box-shadow:0 8px 25px rgba(22,75,145,.04);
        }

        .module-toolbar {
            display:flex;
            gap:12px;
            flex-wrap:wrap;
            margin-bottom:18px;
        }

        .module-input {
            border:1px solid #d7e4f5;
            border-radius:8px;
            padding:11px 12px;
            min-width:180px;
            max-width:100%;
            background:#fff;
            color:#15365f;
        }

        .module-table-wrap {
            overflow-x:auto;
        }

        .module-table {
            width:100%;
            border-collapse:collapse;
            min-width:650px;
        }

        .module-table th {
            text-align:left;
            font-size:11px;
            letter-spacing:.7px;
            color:#64748b;
            padding:13px 12px;
            background:#f4f8ff;
            border-bottom:1px solid #e1eaf6;
            white-space:nowrap;
        }

        .module-table td {
            padding:14px 12px;
            border-bottom:1px solid #edf2f9;
            font-size:13px;
        }

        .module-table tr:last-child td {
            border-bottom:0;
        }

        .assigned-agent-cell {
            min-width:145px;
            color:#1769e0;
            font-weight:700;
        }

        .assigned-agent-cell.unassigned {
            color:#94a3b8;
            font-weight:500;
        }

        .status-pill {
            display:inline-block;
            border-radius:30px;
            padding:5px 10px;
            background:#edf4ff;
            color:#1769e0;
            font-size:11px;
            font-weight:700;
            text-transform:capitalize;
        }

        .status-pill.confirmed,
        .status-pill.converted,
        .status-pill.qualified,
        .agent-status-active {
            background:#e8f7ef;
            color:#16834b;
        }

        .status-pill.rejected,
        .status-pill.lost,
        .agent-status-inactive {
            background:#fff0f0;
            color:#c13d3d;
        }

        .status-pill.pending,
        .status-pill.new {
            background:#fff7e8;
            color:#a66b08;
        }

        .module-form {
            display:grid;
            grid-template-columns:repeat(2,minmax(0,1fr));
            gap:14px;
        }

        .module-form label {
            display:flex;
            flex-direction:column;
            gap:7px;
            font-size:12px;
            font-weight:700;
            color:#48617f;
        }

        .module-form .full {
            grid-column:1/-1;
        }

        .module-empty {
            text-align:center;
            padding:35px 12px;
            color:#64748b;
        }

        .module-actions {
            display:flex;
            gap:7px;
            flex-wrap:wrap;
        }

        .module-small-button {
            border:1px solid #c9dcf7;
            background:#f4f8ff;
            color:#1769e0;
            border-radius:7px;
            padding:6px 9px;
            cursor:pointer;
            font-size:11px;
            font-weight:700;
        }

        .module-small-button.danger {
            color:#c13d3d;
            background:#fff5f5;
            border-color:#f4d0d0;
        }

        .module-message {
            margin-top:12px;
            color:#c13d3d;
            font-size:13px;
        }

        .report-grid {
            display:grid;
            grid-template-columns:repeat(3,minmax(0,1fr));
            gap:14px;
        }

        .report-card,
        .report-stat {
            padding:20px;
            border:1px solid #e1eaf6;
            border-radius:12px;
            background:#fff;
        }

        .report-stat span {
            display:block;
            color:#64748b;
            font-size:12px;
            margin-bottom:8px;
        }

        .report-stat strong {
            display:block;
            font-size:22px;
            color:#1769e0;
        }

        .lead-autocomplete {
            position:relative;
            width:100%;
        }

        .lead-autocomplete input {
            width:100%;
            box-sizing:border-box;
        }

        .lead-suggestions {
            position:absolute;
            top:calc(100% + 5px);
            left:0;
            right:0;
            z-index:1000;
            background:#fff;
            border:1px solid #d7e4f5;
            border-radius:10px;
            box-shadow:0 12px 30px rgba(22,75,145,.12);
            max-height:240px;
            overflow-y:auto;
            display:none;
        }

        .lead-suggestion-item {
            padding:12px 14px;
            cursor:pointer;
            border-bottom:1px solid #edf2f9;
        }

        .lead-suggestion-item:hover {
            background:#f0f6ff;
        }

        .lead-suggestion-item strong,
        .lead-suggestion-item small {
            display:block;
        }

        .lead-suggestion-item strong {
            color:#15365f;
            font-size:13px;
        }

        .lead-suggestion-item small {
            margin-top:4px;
            color:#64748b;
            font-size:11px;
        }

        .lead-no-results {
            padding:14px;
            color:#64748b;
            font-size:13px;
        }

        .lead-selected-message {
            display:block;
            margin-top:7px;
            color:#16834b;
            font-size:11px;
            font-weight:700;
        }

        .report-loading,
        .report-empty {
            padding:30px 15px;
            text-align:center;
            color:#64748b;
        }

        .report-empty h3 {
            color:#15365f;
            margin:0 0 8px;
        }

        .agent-report-header {
            display:flex;
            justify-content:space-between;
            align-items:center;
            gap:16px;
            flex-wrap:wrap;
            margin-bottom:20px;
        }

        .agent-report-header h2 {
            margin:0 0 4px;
            color:#103b75;
        }

        .agent-report-header p {
            margin:0;
            color:#64748b;
            font-size:13px;
        }

        .primary-btn {
            border:0;
            border-radius:9px;
            background:#1769e0;
            color:#fff;
            padding:11px 17px;
            cursor:pointer;
            font-weight:700;
        }

        .agent-report-summary {
            display:grid;
            grid-template-columns:repeat(6,minmax(0,1fr));
            gap:12px;
            margin-bottom:22px;
        }

        .agent-report-table-wrap {
            overflow-x:auto;
            border:1px solid #e1eaf6;
            border-radius:12px;
            background:#fff;
        }

        .agent-report-table {
            width:100%;
            border-collapse:collapse;
            min-width:820px;
        }

        .agent-report-table th {
            text-align:left;
            font-size:11px;
            letter-spacing:.7px;
            color:#64748b;
            padding:13px 12px;
            background:#f4f8ff;
            border-bottom:1px solid #e1eaf6;
        }

        .agent-report-table td {
            padding:14px 12px;
            border-bottom:1px solid #edf2f9;
            font-size:13px;
        }

        .agent-report-table td small {
            display:block;
            color:#64748b;
            font-size:11px;
            margin-top:2px;
        }

        .agent-report-table tfoot th {
            background:#eaf2fc;
            color:#103b75;
            font-size:12px;
            padding:13px 12px;
            border-top:2px solid #c9dcf7;
        }

        .report-rate {
            display:inline-block;
            padding:4px 9px;
            border-radius:30px;
            background:#edf4ff;
            color:#1769e0;
            font-size:11px;
            font-weight:700;
        }

        .report-money {
            font-weight:700;
            color:#103b75;
        }

        .report-footnote {
            margin-top:16px;
            font-size:12px;
            color:#64748b;
        }

        .agent-summary-grid {
            display:grid;
            grid-template-columns:repeat(3,minmax(0,1fr));
            gap:14px;
            margin-bottom:20px;
        }

        .agent-summary-card {
            padding:20px;
            background:#fff;
            border:1px solid #e1eaf6;
            border-radius:12px;
        }

        .agent-summary-card span {
            display:block;
            color:#64748b;
            font-size:12px;
        }

        .agent-summary-card strong {
            display:block;
            color:#1769e0;
            font-size:25px;
            margin-top:8px;
        }

        .agent-identity {
            display:flex;
            align-items:center;
            gap:10px;
        }

        .agent-avatar {
            width:34px;
            height:34px;
            border-radius:50%;
            display:flex;
            align-items:center;
            justify-content:center;
            background:#edf4ff;
            color:#1769e0;
            font-weight:800;
        }

        .agent-identity small {
            display:block;
            color:#64748b;
            margin-top:3px;
        }

        @media(max-width:900px) {
            .agent-report-summary {
                grid-template-columns:repeat(3,minmax(0,1fr));
            }
        }

        @media(max-width:700px) {
            .module-form,
            .report-grid {
                grid-template-columns:1fr;
            }

            .agent-report-summary {
                grid-template-columns:repeat(2,minmax(0,1fr));
            }

            .agent-summary-grid {
                grid-template-columns:1fr;
            }

            .module-heading h1 {
                font-size:24px;
            }
        }
    `;

    document.head.appendChild(style);
}


/* =========================================================
   MODULE LAYOUT
========================================================= */

function moduleRoot() {
    return document.querySelector(".content");
}

function moduleHeader(title, description, action = "") {
    return `
        <div class="module-heading">
            <div>
                <span class="module-kicker">LEADFLOW WORKSPACE</span>
                <h1>${escapeHTML(title)}</h1>
                <p>${escapeHTML(description)}</p>
            </div>
            ${action}
        </div>
    `;
}

function statusBadge(status) {
    const safe = String(status || "unknown").toLowerCase();

    return `
        <span class="status-pill ${escapeHTML(safe)}">
            ${escapeHTML(safe.replaceAll("_", " "))}
        </span>
    `;
}

function moduleTable(headers, rows) {
    return `
        <div class="module-table-wrap">
            <table class="module-table">
                <thead>
                    <tr>
                        ${headers.map(header =>
                            `<th>${escapeHTML(header)}</th>`
                        ).join("")}
                    </tr>
                </thead>
                <tbody>${rows || ""}</tbody>
            </table>
        </div>
    `;
}

function setModuleContent(html) {
    const root = moduleRoot();

    if (!root) return;

    root.innerHTML = `<div class="module-page">${html}</div>`;
    addModuleStyles();
}

function showModuleError(error) {
    showToast(error.message || "Something went wrong.", "error");
}


/* =========================================================
   NAVIGATION
========================================================= */

const PAGE_LABELS = {
    overview: "Overview",
    leads: "Lead management",
    agents: "Agent management",
    deposits: "Deposits",
    commissions: "Commissions",
    reports: "Performance reports",
    radar: "Revenue Radar"
};

function updateRoleNavigation() {
    document.querySelectorAll("[data-admin-only]").forEach(item => {
        item.style.display = isAdmin() ? "" : "none";
    });
}

function restoreDashboardView() {
    const root = moduleRoot();

    if (!root) return;

    if (originalDashboardHTML === null) {
        originalDashboardHTML = root.innerHTML;
    }

    root.innerHTML = originalDashboardHTML;
}

function setActiveNavigation(page) {
    if (!PAGE_LABELS[page]) return;

    if (page === "agents" && !isAdmin()) {
        showToast(
            "Agent Management is available to administrators only.",
            "error"
        );
        return;
    }

    currentPage = page;

    document.querySelectorAll("[data-page]").forEach(item => {
        const active = item.dataset.page === page;

        item.classList.toggle("active", active);

        if (active) {
            item.setAttribute("aria-current", "page");
        } else {
            item.removeAttribute("aria-current");
        }
    });

    if ($("breadcrumbPage")) {
        $("breadcrumbPage").textContent = PAGE_LABELS[page];
    }

    if (page === "overview" || page === "radar") {
        restoreDashboardView();

        if (getToken()) loadDashboard();

        return;
    }

    if (!getToken()) {
        openLoginModal();
        showToast("Please sign in to access your workspace.", "error");
        return;
    }

    if (page === "leads") showLeads();
    else if (page === "deposits") showDeposits();
    else if (page === "commissions") showCommissions();
    else if (page === "agents") showAgents();
    else if (page === "reports") showReports();
}


/* =========================================================
   LEADS
========================================================= */

async function showLeads() {
    setModuleContent(`
        ${moduleHeader(
            "Lead management",
            "Create, track and manage your sales opportunities.",
            isAdmin()
                ? '<button class="module-button" data-action="show-lead-form">+ Add lead</button>'
                : ""
        )}

        <div id="leadFormArea"></div>

        <div class="module-panel">
            <div class="module-toolbar">
                <input class="module-input"
                       id="leadSearch"
                       placeholder="Search leads...">

                <select class="module-input" id="leadStatusFilter">
                    <option value="">All statuses</option>
                    <option value="new">New</option>
                    <option value="contacted">Contacted</option>
                    <option value="qualified">Qualified</option>
                    <option value="converted">Converted</option>
                    <option value="lost">Lost</option>
                </select>

                <button class="module-button secondary" data-action="load-leads">
                    Search / Refresh
                </button>
            </div>

            <div id="leadsTable">
                <div class="module-empty">Loading leads...</div>
            </div>
        </div>
    `);

    await loadLeads();
}

async function loadLeads() {
    const container = $("leadsTable");

    if (!container) return;

    container.innerHTML =
        '<div class="module-empty">Loading leads...</div>';

    try {
        const search = $("leadSearch")?.value.trim() || "";
        const status = $("leadStatusFilter")?.value || "";

        const params = new URLSearchParams({
            skip: "0",
            limit: "100"
        });

        if (search) params.set("search", search);
        if (status) params.set("status", status);

        const result = await apiRequest(`/leads/?${params}`);
        const leads = extractList(result);

        if (!leads.length) {
            container.innerHTML =
                '<div class="module-empty">No leads found.</div>';
            return;
        }

        const rows = leads.map(lead => {
            const statusActions = isAdmin()
                ? `
                    <select class="module-input"
                            data-lead-status="${Number(lead.id)}">
                        ${["new", "contacted", "qualified", "converted", "lost"]
                            .map(status => `
                                <option value="${status}"
                                    ${getLeadStatus(lead) === status ? "selected" : ""}>
                                    ${status}
                                </option>
                            `).join("")}
                    </select>
                `
                : statusBadge(lead.status);

            const assignedAgent = getAssignedAgentName(lead);

            const assignmentClass =
                assignedAgent === "Unassigned"
                    ? "assigned-agent-cell unassigned"
                    : "assigned-agent-cell";

            return `
                <tr>
                    <td><strong>#${Number(lead.id)}</strong></td>
                    <td><strong>${escapeHTML(lead.customer_name || "-")}</strong></td>
                    <td class="${assignmentClass}">${escapeHTML(assignedAgent)}</td>
                    <td>${escapeHTML(lead.company_name || "-")}</td>
                    <td>${escapeHTML(lead.phone || "-")}</td>
                    <td>${statusActions}</td>
                    <td>${formatDate(lead.created_at)}</td>
                </tr>
            `;
        }).join("");

        container.innerHTML = moduleTable(
            [
                "ID",
                "Customer",
                "Assigned Agent",
                "Company",
                "Phone",
                "Status",
                "Created"
            ],
            rows
        );

    } catch (error) {
        container.innerHTML =
            `<div class="module-empty">${escapeHTML(error.message)}</div>`;
    }
}


/* =========================================================
   CREATE LEAD
========================================================= */

function showLeadForm() {
    if (!isAdmin()) return;

    const area = $("leadFormArea");

    if (!area) return;

    area.innerHTML = `
        <div class="module-panel">
            <h3>Create new lead</h3>

            <form id="leadCreateForm" class="module-form">
                <label>
                    Customer name *
                    <input class="module-input" name="customer_name" required>
                </label>

                <label>
                    Phone *
                    <input class="module-input" name="phone" required>
                </label>

                <label>
                    Email
                    <input class="module-input" name="email" type="email">
                </label>

                <label>
                    Company
                    <input class="module-input" name="company_name">
                </label>

                <label>
                    Source
                    <input class="module-input" name="source" placeholder="Website, referral...">
                </label>

                <label>
                    Status
                    <select class="module-input" name="status">
                        <option value="new">New</option>
                        <option value="contacted">Contacted</option>
                        <option value="qualified">Qualified</option>
                        <option value="converted">Converted</option>
                        <option value="lost">Lost</option>
                    </select>
                </label>

                <label class="full">
                    Notes
                    <textarea class="module-input" name="notes" rows="3"></textarea>
                </label>

                <div class="full module-actions">
                    <button class="module-button" type="submit">Save lead</button>
                    <button class="module-button secondary"
                            type="button"
                            data-action="close-lead-form">
                        Cancel
                    </button>
                </div>

                <div class="full module-message" id="leadFormMessage"></div>
            </form>
        </div>
    `;
}

async function createLead(event) {
    event.preventDefault();

    if (!isAdmin()) return;

    const form = event.target;
    const message = $("leadFormMessage");

    const payload = Object.fromEntries(
        new FormData(form).entries()
    );

    Object.keys(payload).forEach(key => {
        if (payload[key] === "") payload[key] = null;
    });

    try {
        await apiRequest("/leads/", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        showToast("Lead created successfully.");

        form.reset();

        if ($("leadFormArea")) {
            $("leadFormArea").innerHTML = "";
        }

        await loadLeads();
        await loadDashboard();

    } catch (error) {
        if (message) message.textContent = error.message;
    }
}

async function updateLeadStatus(id, status) {
    try {
        await apiRequest(`/leads/${id}`, {
            method: "PATCH",
            body: JSON.stringify({ status })
        });

        showToast("Lead status updated.");

        await loadLeads();
        await loadDashboard();

    } catch (error) {
        showModuleError(error);
    }
}


/* =========================================================
   DEPOSITS
========================================================= */

async function showDeposits() {
    setModuleContent(`
        ${moduleHeader(
            "Deposits",
            "Record payments and track deposit confirmations.",
            '<button class="module-button" data-action="show-deposit-form">+ Record deposit</button>'
        )}

        <div id="depositFormArea"></div>

        <div class="module-panel">
            <div class="module-toolbar">
                <select class="module-input" id="depositStatusFilter">
                    <option value="">All deposits</option>
                    <option value="pending">Pending</option>
                    <option value="confirmed">Confirmed</option>
                    <option value="rejected">Rejected</option>
                </select>

                <button class="module-button secondary" data-action="load-deposits">
                    Refresh
                </button>
            </div>

            <div id="depositsTable">
                <div class="module-empty">Loading deposits...</div>
            </div>
        </div>
    `);

    await loadDeposits();
}


/* =========================================================
   DEPOSIT AUTOCOMPLETE FORM
========================================================= */

async function showDepositForm() {
    const area = $("depositFormArea");

    if (!area) return;

    area.innerHTML = `
        <div class="module-panel">
            <h3>Record a deposit</h3>
            <div class="module-empty">Loading available leads...</div>
        </div>
    `;

    try {
        const result = await apiRequest("/leads/?skip=0&limit=100");

        depositSearchLeads = extractList(result).filter(lead =>
            getLeadStatus(lead) === "converted"
        );

        if (!area.isConnected) return;

        if (!depositSearchLeads.length) {
            area.innerHTML = `
                <div class="module-panel">
                    <h3>Record a deposit</h3>

                    <div class="module-empty">
                        No converted leads are available.
                        <br><br>
                        Convert a lead first, then you can record its deposit.
                    </div>

                    <button class="module-button secondary"
                            type="button"
                            data-action="close-deposit-form">
                        Close
                    </button>
                </div>
            `;
            return;
        }

        area.innerHTML = `
            <div class="module-panel">
                <h3>Record a deposit</h3>

                <form id="depositCreateForm" class="module-form">
                    <label>
                        Search lead *
                        <div class="lead-autocomplete">
                            <input class="module-input"
                                   type="text"
                                   id="depositLeadSearch"
                                   placeholder="Type customer name or company name..."
                                   autocomplete="off"
                                   required>

                            <input type="hidden"
                                   name="lead_id"
                                   id="selectedDepositLeadId">

                            <div class="lead-suggestions"
                                 id="depositLeadSuggestions">
                            </div>
                        </div>

                        <span class="lead-selected-message"
                              id="selectedLeadMessage">
                        </span>
                    </label>

                    <label>
                        Deposit amount *
                        <input class="module-input"
                               type="number"
                               name="amount"
                               min="0.01"
                               step="0.01"
                               placeholder="Enter deposit amount"
                               required>
                    </label>

                    <div class="full module-actions">
                        <button class="module-button" type="submit">
                            Save deposit
                        </button>

                        <button class="module-button secondary"
                                type="button"
                                data-action="close-deposit-form">
                            Cancel
                        </button>
                    </div>

                    <div class="full module-message"
                         id="depositFormMessage">
                    </div>
                </form>
            </div>
        `;

    } catch (error) {
        if (!area.isConnected) return;

        area.innerHTML = `
            <div class="module-panel">
                <h3>Record a deposit</h3>

                <div class="module-message">
                    ${escapeHTML(error.message)}
                </div>

                <button class="module-button secondary"
                        type="button"
                        data-action="close-deposit-form">
                    Close
                </button>
            </div>
        `;
    }
}

function renderDepositLeadSuggestions(searchText) {
    const suggestions = $("depositLeadSuggestions");

    if (!suggestions) return;

    if ($("selectedDepositLeadId")) {
        $("selectedDepositLeadId").value = "";
    }

    if ($("selectedLeadMessage")) {
        $("selectedLeadMessage").textContent = "";
    }

    const search = String(searchText || "").trim().toLowerCase();

    if (!search) {
        suggestions.style.display = "none";
        suggestions.innerHTML = "";
        return;
    }

    const matches = depositSearchLeads.filter(lead => {
        const customer = String(
            lead.customer_name || lead.name || ""
        ).toLowerCase();

        const company = String(lead.company_name || "").toLowerCase();
        const phone = String(lead.phone || "").toLowerCase();

        return (
            customer.includes(search) ||
            company.includes(search) ||
            phone.includes(search)
        );
    });

    suggestions.style.display = "block";

    if (!matches.length) {
        suggestions.innerHTML = `
            <div class="lead-no-results">
                No matching converted leads found.
            </div>
        `;
        return;
    }

    suggestions.innerHTML = matches.slice(0, 20).map(lead => {
        const name =
            lead.customer_name ||
            lead.name ||
            `Lead #${lead.id}`;

        return `
            <div class="lead-suggestion-item"
                 data-deposit-lead-id="${Number(lead.id)}"
                 role="option"
                 tabindex="0">

                <strong>${escapeHTML(name)}</strong>

                <small>
                    ${escapeHTML(lead.company_name || "No company")}
                    ${lead.phone ? " · " + escapeHTML(lead.phone) : ""}
                </small>
            </div>
        `;
    }).join("");
}

function selectDepositLead(leadId) {
    const lead = depositSearchLeads.find(item =>
        Number(item.id) === Number(leadId)
    );

    if (!lead) return;

    const name =
        lead.customer_name ||
        lead.name ||
        `Lead #${lead.id}`;

    const company = lead.company_name
        ? ` — ${lead.company_name}`
        : "";

    if ($("depositLeadSearch")) {
        $("depositLeadSearch").value = name + company;
    }

    if ($("selectedDepositLeadId")) {
        $("selectedDepositLeadId").value = lead.id;
    }

    if ($("selectedLeadMessage")) {
        $("selectedLeadMessage").textContent = "✓ Selected: " + name;
    }

    if ($("depositLeadSuggestions")) {
        $("depositLeadSuggestions").style.display = "none";
    }
}

async function createDeposit(event) {
    event.preventDefault();

    const form = event.target;
    const message = $("depositFormMessage");

    const formData = new FormData(form);
    const leadId = Number($("selectedDepositLeadId")?.value);
    const amount = Number(formData.get("amount"));

    if (!leadId) {
        if (message) {
            message.textContent =
                "Please search and select a lead from the suggestions.";
        }

        $("depositLeadSearch")?.focus();
        return;
    }

    if (!Number.isFinite(amount) || amount <= 0) {
        if (message) {
            message.textContent = "Please enter a valid deposit amount.";
        }
        return;
    }

    try {
        await apiRequest("/deposits/", {
            method: "POST",
            body: JSON.stringify({
                lead_id: leadId,
                amount
            })
        });

        showToast("Deposit recorded successfully.");

        if ($("depositFormArea")) {
            $("depositFormArea").innerHTML = "";
        }

        depositSearchLeads = [];

        await loadDeposits();
        await loadDashboard();

    } catch (error) {
        if (message) message.textContent = error.message;
    }
}

async function loadDeposits() {
    const container = $("depositsTable");

    if (!container) return;

    container.innerHTML =
        '<div class="module-empty">Loading deposits...</div>';

    try {
        const status = $("depositStatusFilter")?.value || "";

        const params = new URLSearchParams({
            skip: "0",
            limit: "100"
        });

        if (status) params.set("deposit_status", status);

        const result = await apiRequest(`/deposits/?${params}`);
        const deposits = extractList(result);

        if (!deposits.length) {
            container.innerHTML =
                '<div class="module-empty">No deposits found.</div>';
            return;
        }

        const rows = deposits.map(deposit => {
            const depositStatus = String(
                deposit.status || deposit.deposit_status || "unknown"
            ).toLowerCase();

            let actions = statusBadge(depositStatus);

            if (isAdmin() && depositStatus === "pending") {
                actions = `
                    ${statusBadge(depositStatus)}

                    <div class="module-actions" style="margin-top:7px">
                        <button class="module-small-button"
                                data-action="confirm-deposit"
                                data-id="${Number(deposit.id)}">
                            Confirm
                        </button>

                        <button class="module-small-button danger"
                                data-action="reject-deposit"
                                data-id="${Number(deposit.id)}">
                            Reject
                        </button>
                    </div>
                `;
            }

            return `
                <tr>
                    <td><strong>#${Number(deposit.id)}</strong></td>
                    <td>#${escapeHTML(deposit.lead_id)}</td>
                    <td>${money(deposit.amount)}</td>
                    <td>${actions}</td>
                    <td>${formatDate(deposit.created_at)}</td>
                </tr>
            `;
        }).join("");

        container.innerHTML = moduleTable(
            ["Deposit ID", "Lead ID", "Amount", "Status / Action", "Date"],
            rows
        );

    } catch (error) {
        container.innerHTML =
            `<div class="module-empty">${escapeHTML(error.message)}</div>`;
    }
}

async function changeDepositStatus(id, action) {
    if (!isAdmin()) {
        showToast("Only administrators can review deposits.", "error");
        return;
    }

    const confirmed = window.confirm(
        action === "confirm"
            ? "Confirm this deposit?"
            : "Reject this deposit?"
    );

    if (!confirmed) return;

    try {
        await apiRequest(`/deposits/${id}/${action}`, {
            method: "POST"
        });

        showToast(
            `Deposit ${action === "confirm" ? "confirmed" : "rejected"} successfully.`
        );

        await loadDeposits();
        await loadDashboard();

    } catch (error) {
        showModuleError(error);
    }
}


/* =========================================================
   COMMISSIONS
========================================================= */

async function showCommissions() {
    setModuleContent(`
        ${moduleHeader(
            "Commissions",
            "Review commission earnings generated from confirmed deposits."
        )}

        <div class="module-panel">
            <div id="commissionsTable">
                <div class="module-empty">Loading commissions...</div>
            </div>
        </div>
    `);

    await loadCommissions();
}

async function loadCommissions() {
    const container = $("commissionsTable");

    if (!container) return;

    container.innerHTML =
        '<div class="module-empty">Loading commissions...</div>';

    try {
        const commissionResult = await apiRequest(
            "/commissions/?skip=0&limit=100"
        );

        const commissions = extractList(commissionResult);

        if (!commissions.length) {
            container.innerHTML =
                '<div class="module-empty">No commission records found.</div>';
            return;
        }

        let users = [];

        try {
            users = extractList(await apiRequest("/users/"));
        } catch (error) {
            console.warn("Unable to fetch users for commission names:", error);
        }

        const agentNameMap = new Map();

        users.forEach(user => {
            if (user.id === undefined || user.id === null) return;

            const name =
                user.full_name ||
                user.name ||
                user.username ||
                user.email;

            if (name) {
                agentNameMap.set(String(user.id), String(name));
            }
        });

        const rows = commissions.map(item => {
            const agentId =
                item.agent_id ??
                item.user_id ??
                item.agent?.id ??
                null;

            const agentName =
                item.agent_name ||
                item.assigned_agent_name ||
                item.agent?.full_name ||
                item.agent?.name ||
                (agentId !== null
                    ? agentNameMap.get(String(agentId))
                    : null) ||
                (agentId !== null
                    ? `Agent #${agentId}`
                    : "Unknown agent");

            const ruleVersion = String(item.rule_version ?? "-");

            const formattedRuleVersion =
                ruleVersion === "-"
                    ? "-"
                    : /^v/i.test(ruleVersion)
                        ? ruleVersion
                        : `v${ruleVersion}`;

            return `
                <tr>
                    <td><strong>#${escapeHTML(item.id)}</strong></td>
                    <td>#${escapeHTML(item.deposit_id)}</td>
                    <td><strong>${escapeHTML(agentName)}</strong></td>
                    <td>${money(item.deposit_amount)}</td>
                    <td>${Number(item.percentage || 0)}%</td>
                    <td><strong>${money(item.commission_amount)}</strong></td>
                    <td>${escapeHTML(formattedRuleVersion)}</td>
                    <td>${formatDate(item.created_at)}</td>
                </tr>
            `;
        }).join("");

        container.innerHTML = moduleTable(
            [
                "ID",
                "Deposit",
                "Agent",
                "Deposit amount",
                "Rate",
                "Commission",
                "Rule version",
                "Date"
            ],
            rows
        );

    } catch (error) {
        console.error("Commission loading error:", error);

        container.innerHTML =
            `<div class="module-empty">${escapeHTML(error.message)}</div>`;
    }
}


/* =========================================================
   PERFORMANCE REPORTS
========================================================= */

function reportCurrency(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(Number(value || 0));
}

async function showReports() {
    setModuleContent(`
        ${moduleHeader(
            "Performance reports",
            "Monitor lead activity, deposits and commission performance."
        )}

        <div id="reportsContent">
            <div class="module-empty">Loading reports...</div>
        </div>
    `);

    await loadReports();
}

async function loadReports() {
    const container = $("reportsContent");

    if (!container) return;

    container.innerHTML = `
        <div class="report-loading">
            Loading agent performance reports...
        </div>
    `;

    try {
        let agents = [];

        if (isAdmin()) {
            const usersResponse = await apiRequest("/users/");

            agents = extractList(usersResponse).filter(user =>
                String(user.role || user.user_role || "").toLowerCase() === "agent"
            );

        } else if (currentUser) {
            agents = [currentUser];
        }

        if (!agents.length) {
            container.innerHTML = `
                <div class="report-empty">
                    <h3>No agents found</h3>
                    <p>Create an agent account to view agent-wise reports.</p>
                </div>
            `;

            window.agentReportRows = [];
            return;
        }

        const results = await Promise.all(
            agents.map(async agent => {
                try {
                    const report = await apiRequest(
                        `/reports/agents/${agent.id}`
                    );

                    const totalLeads = getReportNumber(report, [
                        "leads_assigned",
                        "total_leads",
                        "leads",
                        "total"
                    ]);

                    const convertedLeads = getReportNumber(report, [
                        "converted_leads",
                        "converted"
                    ]);

                    const counts = getCorrectLeadCounts(
                        totalLeads,
                        convertedLeads
                    );

                    const confirmedDeposits = getReportNumber(report, [
                        "confirmed_deposits",
                        "total_confirmed_deposits"
                    ]);

                    const revenue = getReportNumber(report, [
                        "confirmed_deposit_amount",
                        "total_revenue",
                        "revenue",
                        "confirmed_amount"
                    ]);

                    const commission = getReportNumber(report, [
                        "total_commission",
                        "commission"
                    ]);

                    return {
                        id: agent.id,

                        name:
                            report.agent_name ||
                            agent.full_name ||
                            agent.name ||
                            agent.username ||
                            agent.email ||
                            `Agent #${agent.id}`,

                        email: agent.email || "",

                        leads: counts.total,
                        converted: counts.converted,

                        conversionRate: getConversionRate(
                            counts.total,
                            counts.converted
                        ),

                        confirmedDeposits,
                        revenue,
                        commission
                    };

                } catch (error) {
                    console.error(
                        `Report failed for agent ${agent.id}:`,
                        error
                    );

                    return null;
                }
            })
        );

        window.agentReportRows = results.filter(Boolean);

        if (!window.agentReportRows.length) {
            container.innerHTML = `
                <div class="report-empty">
                    <h3>Unable to load reports</h3>
                    <p>Please check the reports API and try again.</p>
                </div>
            `;
            return;
        }

        const totals = window.agentReportRows.reduce((sum, agent) => {
            sum.leads += agent.leads;
            sum.converted += agent.converted;
            sum.deposits += agent.confirmedDeposits;
            sum.revenue += agent.revenue;
            sum.commission += agent.commission;

            return sum;
        }, {
            leads: 0,
            converted: 0,
            deposits: 0,
            revenue: 0,
            commission: 0
        });

        const correctedTotals = getCorrectLeadCounts(
            totals.leads,
            totals.converted
        );

        totals.leads = correctedTotals.total;
        totals.converted = correctedTotals.converted;

        const overallConversion = getConversionRate(
            totals.leads,
            totals.converted
        );

        container.innerHTML = `
            <div class="agent-report-header">
                <div>
                    <h2>Agent Performance</h2>
                    <p>Revenue and conversion performance by agent</p>
                </div>

                <button class="primary-btn"
                        type="button"
                        data-action="download-report-pdf">
                    Download PDF
                </button>
            </div>

            <div class="agent-report-summary">
                <div class="report-stat">
                    <span>Total Agents</span>
                    <strong>${window.agentReportRows.length}</strong>
                </div>

                <div class="report-stat">
                    <span>Total Leads</span>
                    <strong>${totals.leads}</strong>
                </div>

                <div class="report-stat">
                    <span>Converted Leads</span>
                    <strong>${totals.converted}</strong>
                </div>

                <div class="report-stat">
                    <span>Conversion Rate</span>
                    <strong>${overallConversion.toFixed(1)}%</strong>
                </div>

                <div class="report-stat">
                    <span>Revenue Generated</span>
                    <strong>${reportCurrency(totals.revenue)}</strong>
                </div>

                <div class="report-stat">
                    <span>Total Commission</span>
                    <strong>${reportCurrency(totals.commission)}</strong>
                </div>
            </div>

            <div class="agent-report-table-wrap">
                <table class="agent-report-table">
                    <thead>
                        <tr>
                            <th>Agent</th>
                            <th>Total Leads</th>
                            <th>Converted</th>
                            <th>Conversion</th>
                            <th>Confirmed Deposits</th>
                            <th>Revenue Generated</th>
                            <th>Commission</th>
                        </tr>
                    </thead>

                    <tbody>
                        ${window.agentReportRows.map(agent => `
                            <tr>
                                <td>
                                    <strong>${escapeHTML(agent.name)}</strong>
                                    <small>${escapeHTML(agent.email)}</small>
                                </td>

                                <td>${agent.leads}</td>
                                <td>${agent.converted}</td>

                                <td>
                                    <span class="report-rate">
                                        ${agent.conversionRate.toFixed(1)}%
                                    </span>
                                </td>

                                <td>${agent.confirmedDeposits}</td>

                                <td class="report-money">
                                    ${reportCurrency(agent.revenue)}
                                </td>

                                <td class="report-money">
                                    ${reportCurrency(agent.commission)}
                                </td>
                            </tr>
                        `).join("")}
                    </tbody>

                    <tfoot>
                        <tr>
                            <th>Total</th>
                            <th>${totals.leads}</th>
                            <th>${totals.converted}</th>
                            <th>${overallConversion.toFixed(1)}%</th>
                            <th>${totals.deposits}</th>
                            <th>${reportCurrency(totals.revenue)}</th>
                            <th>${reportCurrency(totals.commission)}</th>
                        </tr>
                    </tfoot>
                </table>
            </div>

            <p class="report-footnote">
                Revenue represents confirmed deposit amounts.
                Commission represents commission earned on confirmed deposits.
            </p>
        `;

    } catch (error) {
        console.error("Agent reports error:", error);

        container.innerHTML = `
            <div class="report-empty">
                <h3>Could not load reports</h3>
                <p>${escapeHTML(error.message || "Please try again.")}</p>
            </div>
        `;
    }
}

function getReportNumber(report, keys) {
    return getNumber(report, keys, 0);
}


/* =========================================================
   DOWNLOAD REPORT PDF
========================================================= */

function downloadAgentReportPDF() {
    const rows = window.agentReportRows || [];

    if (!rows.length) {
        alert("No report data available to download.");
        return;
    }

    const total = rows.reduce((sum, agent) => {
        sum.leads += Number(agent.leads || 0);
        sum.converted += Number(agent.converted || 0);
        sum.deposits += Number(agent.confirmedDeposits || 0);
        sum.revenue += Number(agent.revenue || 0);
        sum.commission += Number(agent.commission || 0);

        return sum;
    }, {
        leads: 0,
        converted: 0,
        deposits: 0,
        revenue: 0,
        commission: 0
    });

    const counts = getCorrectLeadCounts(
        total.leads,
        total.converted
    );

    total.leads = counts.total;
    total.converted = counts.converted;

    const conversion = getConversionRate(
        total.leads,
        total.converted
    ).toFixed(1);

    const reportDate = new Date().toLocaleDateString("en-IN");

    const printWindow = window.open("", "_blank");

    if (!printWindow) {
        alert("Please allow pop-ups to download the PDF report.");
        return;
    }

    const tableRows = rows.map(agent => {
        const leadCounts = getCorrectLeadCounts(
            agent.leads,
            agent.converted
        );

        const agentConversion = getConversionRate(
            leadCounts.total,
            leadCounts.converted
        ).toFixed(1);

        return `
            <tr>
                <td>${escapeHTML(agent.name)}</td>
                <td>${leadCounts.total}</td>
                <td>${leadCounts.converted}</td>
                <td>${agentConversion}%</td>
                <td>${agent.confirmedDeposits}</td>
                <td>${reportCurrency(agent.revenue)}</td>
                <td>${reportCurrency(agent.commission)}</td>
            </tr>
        `;
    }).join("");

    printWindow.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <title>LeadFlow CRM - Agent Performance Report</title>
            <meta charset="UTF-8">

            <style>
                body {
                    font-family:Arial,sans-serif;
                    color:#1e293b;
                    padding:25px;
                }

                h1 {
                    color:#174b91;
                    margin-bottom:5px;
                }

                .subtitle {
                    color:#64748b;
                    margin-bottom:25px;
                }

                .summary {
                    display:grid;
                    grid-template-columns:repeat(3,1fr);
                    gap:12px;
                    margin-bottom:25px;
                }

                .summary div {
                    border:1px solid #dbe5f2;
                    padding:12px;
                    border-radius:8px;
                }

                .summary span {
                    display:block;
                    font-size:11px;
                    color:#64748b;
                    margin-bottom:7px;
                }

                .summary strong {
                    font-size:17px;
                    color:#174b91;
                }

                table {
                    width:100%;
                    border-collapse:collapse;
                    font-size:11px;
                }

                th {
                    background:#174b91;
                    color:white;
                    text-align:left;
                }

                th,td {
                    padding:10px 7px;
                    border:1px solid #dbe5f2;
                }

                tbody tr:nth-child(even) {
                    background:#f4f8fd;
                }

                tfoot {
                    font-weight:bold;
                    background:#eaf2fc;
                }

                .note {
                    margin-top:20px;
                    font-size:10px;
                    color:#64748b;
                }

                @page {
                    size:A4 landscape;
                    margin:12mm;
                }

                @media print {
                    body {
                        padding:0;
                    }
                }
            </style>
        </head>

        <body>
            <h1>LeadFlow CRM</h1>

            <div class="subtitle">
                Agent Performance Report | Generated: ${reportDate}
            </div>

            <div class="summary">
                <div>
                    <span>Total Leads</span>
                    <strong>${total.leads}</strong>
                </div>

                <div>
                    <span>Converted Leads</span>
                    <strong>${total.converted}</strong>
                </div>

                <div>
                    <span>Conversion Rate</span>
                    <strong>${conversion}%</strong>
                </div>

                <div>
                    <span>Confirmed Deposits</span>
                    <strong>${total.deposits}</strong>
                </div>

                <div>
                    <span>Revenue Generated</span>
                    <strong>${reportCurrency(total.revenue)}</strong>
                </div>

                <div>
                    <span>Total Commission</span>
                    <strong>${reportCurrency(total.commission)}</strong>
                </div>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Agent Name</th>
                        <th>Total Leads</th>
                        <th>Converted</th>
                        <th>Conversion</th>
                        <th>Confirmed Deposits</th>
                        <th>Revenue Generated</th>
                        <th>Commission</th>
                    </tr>
                </thead>

                <tbody>${tableRows}</tbody>

                <tfoot>
                    <tr>
                        <td>Total</td>
                        <td>${total.leads}</td>
                        <td>${total.converted}</td>
                        <td>${conversion}%</td>
                        <td>${total.deposits}</td>
                        <td>${reportCurrency(total.revenue)}</td>
                        <td>${reportCurrency(total.commission)}</td>
                    </tr>
                </tfoot>
            </table>

            <div class="note">
                Revenue includes confirmed deposits only.
                Commission is calculated from confirmed deposits.
            </div>

            <script>
                window.onload = function() {
                    window.print();
                };
            <\/script>
        </body>
        </html>
    `);

    printWindow.document.close();
}


/* =========================================================
   AGENT MANAGEMENT - ADMIN ONLY
========================================================= */

async function showAgents() {
    if (!isAdmin()) {
        showToast("Only administrators can manage agents.", "error");
        return;
    }

    setModuleContent(`
        ${moduleHeader(
            "Agent Management",
            "Create, manage and monitor your sales agents.",
            '<button class="module-button" data-action="show-agent-form">+ Add Agent</button>'
        )}

        <div id="agentFormArea"></div>

        <div class="agent-summary-grid">
            <div class="agent-summary-card">
                <span>Total Agents</span>
                <strong id="agentTotalCount">—</strong>
            </div>

            <div class="agent-summary-card">
                <span>Active Agents</span>
                <strong id="agentActiveCount">—</strong>
            </div>

            <div class="agent-summary-card">
                <span>Inactive Agents</span>
                <strong id="agentInactiveCount">—</strong>
            </div>
        </div>

        <div class="module-panel">
            <div class="module-toolbar">
                <input class="module-input"
                       id="agentSearch"
                       placeholder="Search agent by name or email...">

                <select class="module-input" id="agentStatusFilter">
                    <option value="">All agents</option>
                    <option value="active">Active</option>
                    <option value="inactive">Inactive</option>
                </select>

                <button class="module-button secondary"
                        data-action="load-agents">
                    Refresh
                </button>
            </div>

            <div id="agentsTable">
                <div class="module-empty">Loading agents...</div>
            </div>
        </div>
    `);

    await loadAgents();
}

async function loadAgents() {
    const container = $("agentsTable");

    if (!container) return;

    if (!isAdmin()) {
        container.innerHTML =
            '<div class="module-empty">Administrator access required.</div>';
        return;
    }

    container.innerHTML =
        '<div class="module-empty">Loading agents...</div>';

    try {
        const result = await apiRequest("/users/");

        const users = extractList(result);

        const agents = users.filter(user =>
            String(user.role || user.user_role || "").toLowerCase() === "agent"
        );

        const total = agents.length;
        const activeCount = agents.filter(user => Boolean(user.is_active)).length;
        const inactiveCount = total - activeCount;

        if ($("agentTotalCount")) $("agentTotalCount").textContent = total;
        if ($("agentActiveCount")) $("agentActiveCount").textContent = activeCount;
        if ($("agentInactiveCount")) $("agentInactiveCount").textContent = inactiveCount;

        const search = String(
            $("agentSearch")?.value || ""
        ).trim().toLowerCase();

        const status = $("agentStatusFilter")?.value || "";

        const filtered = agents.filter(agent => {
            const name = String(agent.full_name || "").toLowerCase();
            const email = String(agent.email || "").toLowerCase();

            const matchesSearch =
                name.includes(search) ||
                email.includes(search) ||
                String(agent.id).includes(search);

            const matchesStatus =
                !status ||
                (status === "active" && Boolean(agent.is_active)) ||
                (status === "inactive" && !agent.is_active);

            return matchesSearch && matchesStatus;
        });

        if (!filtered.length) {
            container.innerHTML =
                '<div class="module-empty">No matching agents found.</div>';
            return;
        }

        const rows = filtered.map(agent => {
            const name = agent.full_name || "Unnamed Agent";

            const initials = name
                .split(/\s+/)
                .filter(Boolean)
                .slice(0, 2)
                .map(part => part[0])
                .join("")
                .toUpperCase();

            const active = Boolean(agent.is_active);

            const badge = active
                ? '<span class="status-pill agent-status-active">Active</span>'
                : '<span class="status-pill agent-status-inactive">Inactive</span>';

            const action = active
                ? `
                    <button class="module-small-button danger"
                            data-action="toggle-agent"
                            data-id="${Number(agent.id)}"
                            data-active="true">
                        Deactivate
                    </button>
                `
                : `
                    <button class="module-small-button"
                            data-action="toggle-agent"
                            data-id="${Number(agent.id)}"
                            data-active="false">
                        Activate
                    </button>
                `;

            return `
                <tr>
                    <td><strong>#${Number(agent.id)}</strong></td>

                    <td>
                        <div class="agent-identity">
                            <span class="agent-avatar">
                                ${escapeHTML(initials || "A")}
                            </span>

                            <div>
                                <strong>${escapeHTML(name)}</strong>
                                <small>${escapeHTML(agent.email || "")}</small>
                            </div>
                        </div>
                    </td>

                    <td>${badge}</td>

                    <td>
                        <div class="module-actions">
                            <button class="module-small-button"
                                    data-action="edit-agent"
                                    data-id="${Number(agent.id)}">
                                Edit
                            </button>
                            ${action}
                        </div>
                    </td>
                </tr>
            `;
        }).join("");

        container.innerHTML = moduleTable(
            ["ID", "Agent", "Status", "Actions"],
            rows
        );

    } catch (error) {
        container.innerHTML =
            `<div class="module-empty">${escapeHTML(error.message)}</div>`;
    }
}

function showAgentForm() {
    if (!isAdmin()) return;

    const area = $("agentFormArea");

    if (!area) return;

    area.innerHTML = `
        <div class="module-panel">
            <h3>Create new agent</h3>

            <form id="agentCreateForm" class="module-form">
                <label>
                    Full name *
                    <input class="module-input"
                           name="full_name"
                           minlength="2"
                           maxlength="150"
                           required>
                </label>

                <label>
                    Email address *
                    <input class="module-input"
                           type="email"
                           name="email"
                           required>
                </label>

                <label>
                    Password *
                    <input class="module-input"
                           type="password"
                           name="password"
                           minlength="8"
                           required>
                </label>

                <label>
                    Account role
                    <input class="module-input"
                           value="Sales Agent"
                           disabled>
                </label>

                <div class="full module-actions">
                    <button class="module-button" type="submit">
                        Create Agent
                    </button>

                    <button class="module-button secondary"
                            type="button"
                            data-action="close-agent-form">
                        Cancel
                    </button>
                </div>

                <div class="full module-message"
                     id="agentFormMessage">
                </div>
            </form>
        </div>
    `;
}

async function createAgent(event) {
    event.preventDefault();

    if (!isAdmin()) return;

    const form = event.target;
    const message = $("agentFormMessage");

    const formData = new FormData(form);

    const payload = {
        full_name: String(formData.get("full_name") || "").trim(),
        email: String(formData.get("email") || "").trim().toLowerCase(),
        password: String(formData.get("password") || ""),
        role: "agent"
    };

    if (payload.full_name.length < 2) {
        if (message) message.textContent = "Enter a valid full name.";
        return;
    }

    if (payload.password.length < 8) {
        if (message) {
            message.textContent =
                "Password must contain at least 8 characters.";
        }
        return;
    }

    try {
        await apiRequest("/users/", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        showToast("Agent created successfully.");

        if ($("agentFormArea")) {
            $("agentFormArea").innerHTML = "";
        }

        await loadAgents();

    } catch (error) {
        if (message) message.textContent = error.message;
    }
}

async function showAgentEditForm(id) {
    if (!isAdmin()) return;

    const area = $("agentFormArea");

    if (!area) return;

    try {
        const users = extractList(await apiRequest("/users/"));

        const agent = users.find(user =>
            Number(user.id) === Number(id)
        );

        if (!agent) {
            showToast("Agent not found.", "error");
            return;
        }

        area.innerHTML = `
            <div class="module-panel">
                <h3>Edit agent #${Number(agent.id)}</h3>

                <form id="agentEditForm" class="module-form">
                    <input type="hidden"
                           name="id"
                           value="${Number(agent.id)}">

                    <label>
                        Full name *
                        <input class="module-input"
                               name="full_name"
                               value="${escapeHTML(agent.full_name || "")}"
                               minlength="2"
                               maxlength="150"
                               required>
                    </label>

                    <label>
                        Email address
                        <input class="module-input"
                               value="${escapeHTML(agent.email || "")}"
                               disabled>
                    </label>

                    <div class="full module-actions">
                        <button class="module-button" type="submit">
                            Save Changes
                        </button>

                        <button class="module-button secondary"
                                type="button"
                                data-action="close-agent-form">
                            Cancel
                        </button>
                    </div>

                    <div class="full module-message"
                         id="agentEditMessage">
                    </div>
                </form>
            </div>
        `;

        area.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

    } catch (error) {
        showModuleError(error);
    }
}

async function updateAgent(event) {
    event.preventDefault();

    if (!isAdmin()) return;

    const form = event.target;
    const message = $("agentEditMessage");

    const formData = new FormData(form);

    const id = Number(formData.get("id"));
    const fullName = String(
        formData.get("full_name") || ""
    ).trim();

    if (!id || fullName.length < 2) {
        if (message) message.textContent = "Enter a valid agent name.";
        return;
    }

    try {
        await apiRequest(`/users/${id}`, {
            method: "PATCH",
            body: JSON.stringify({
                full_name: fullName
            })
        });

        showToast("Agent updated successfully.");

        if ($("agentFormArea")) {
            $("agentFormArea").innerHTML = "";
        }

        await loadAgents();

    } catch (error) {
        if (message) message.textContent = error.message;
    }
}

async function toggleAgentStatus(id, currentlyActive) {
    if (!isAdmin()) return;

    const nextStatus = !currentlyActive;

    if (!window.confirm(
        `Are you sure you want to ${nextStatus ? "activate" : "deactivate"} this agent?`
    )) {
        return;
    }

    try {
        await apiRequest(`/users/${id}`, {
            method: "PATCH",
            body: JSON.stringify({
                is_active: nextStatus
            })
        });

        showToast(
            nextStatus
                ? "Agent activated successfully."
                : "Agent deactivated successfully."
        );

        await loadAgents();

    } catch (error) {
        showModuleError(error);
    }
}


/* =========================================================
   TOP BAR
========================================================= */

function wireTopBar() {
    $("loginOpenBtn")?.addEventListener("click", event => {
        event.preventDefault();
        openLoginModal();
    });

    $("connectBtn")?.addEventListener("click", () => {
        if (getToken()) {
            loadDashboard();
        } else {
            openLoginModal();
        }
    });

    $("refreshBtn")?.addEventListener("click", () => {
        if (!getToken()) {
            openLoginModal();
            return;
        }

        if (currentPage === "overview" || currentPage === "radar") {
            loadDashboard();
        } else {
            setActiveNavigation(currentPage);
        }

        showToast("Workspace refreshed.");
    });

    $("logoutBtn")?.addEventListener("click", logout);

    $("modalCloseBtn")?.addEventListener("click", closeLoginModal);

    $("mobileMenu")?.addEventListener("click", () => {
        $("sidebar")?.classList.toggle("open");
        $("sidebar")?.classList.toggle("active");
    });

    $("loginModal")?.addEventListener("click", event => {
        if (event.target === $("loginModal")) {
            closeLoginModal();
        }
    });
}


/* =========================================================
   DELEGATED CLICK EVENTS
========================================================= */

document.addEventListener("click", async event => {
    const navButton = event.target.closest("[data-page]");

    if (navButton) {
        event.preventDefault();

        setActiveNavigation(navButton.dataset.page);

        $("sidebar")?.classList.remove("open");
        $("sidebar")?.classList.remove("active");

        return;
    }

    const leadSuggestion = event.target.closest("[data-deposit-lead-id]");

    if (leadSuggestion) {
        event.preventDefault();

        selectDepositLead(leadSuggestion.dataset.depositLeadId);
        return;
    }

    const button = event.target.closest("[data-action]");

    if (!button) return;

    event.preventDefault();

    const action = button.dataset.action;
    const id = Number(button.dataset.id);

    try {
        switch (action) {
            case "show-lead-form":
                showLeadForm();
                break;

            case "close-lead-form":
                if ($("leadFormArea")) {
                    $("leadFormArea").innerHTML = "";
                }
                break;

            case "load-leads":
                await loadLeads();
                break;

            case "show-deposit-form":
                await showDepositForm();
                break;

            case "close-deposit-form":
                if ($("depositFormArea")) {
                    $("depositFormArea").innerHTML = "";
                }
                depositSearchLeads = [];
                break;

            case "load-deposits":
                await loadDeposits();
                break;

            case "confirm-deposit":
                await changeDepositStatus(id, "confirm");
                break;

            case "reject-deposit":
                await changeDepositStatus(id, "reject");
                break;

            case "download-report-pdf":
                downloadAgentReportPDF();
                break;

            case "show-agent-form":
                showAgentForm();
                break;

            case "close-agent-form":
                if ($("agentFormArea")) {
                    $("agentFormArea").innerHTML = "";
                }
                break;

            case "load-agents":
                await loadAgents();
                break;

            case "edit-agent":
                await showAgentEditForm(id);
                break;

            case "toggle-agent":
                await toggleAgentStatus(
                    id,
                    button.dataset.active === "true"
                );
                break;

            default:
                console.warn("Unknown action:", action);
        }

    } catch (error) {
        console.error("Action error:", error);
        showToast(error.message || "Action failed.", "error");
    }
});


/* =========================================================
   INPUT EVENTS
========================================================= */

document.addEventListener("input", event => {
    if (event.target.id === "depositLeadSearch") {
        renderDepositLeadSuggestions(event.target.value);
    }

    if (event.target.id === "agentSearch") {
        if (currentPage === "agents") loadAgents();
    }
});


/* =========================================================
   CLOSE AUTOCOMPLETE WHEN CLICKING OUTSIDE
========================================================= */

document.addEventListener("click", event => {
    if (!event.target.closest(".lead-autocomplete")) {
        const suggestions = $("depositLeadSuggestions");

        if (suggestions) {
            suggestions.style.display = "none";
        }
    }
});


/* =========================================================
   CHANGE EVENTS
========================================================= */

document.addEventListener("change", async event => {
    const statusSelect = event.target.closest("[data-lead-status]");

    if (statusSelect) {
        await updateLeadStatus(
            Number(statusSelect.dataset.leadStatus),
            statusSelect.value
        );
        return;
    }

    if (event.target.id === "leadStatusFilter") {
        await loadLeads();
    }

    if (event.target.id === "depositStatusFilter") {
        await loadDeposits();
    }

    if (event.target.id === "agentStatusFilter") {
        await loadAgents();
    }
});


/* =========================================================
   FORM SUBMISSION
========================================================= */

document.addEventListener("submit", event => {
    const handlers = {
        loginForm: login,
        leadCreateForm: createLead,
        depositCreateForm: createDeposit,
        agentCreateForm: createAgent,
        agentEditForm: updateAgent
    };

    const handler = handlers[event.target.id];

    if (!handler) return;

    event.preventDefault();

    handler(event).catch(error => {
        console.error("Form submission error:", error);
        showToast(
            error.message || "Unable to submit form.",
            "error"
        );
    });
});


/* =========================================================
   KEYBOARD EVENTS
========================================================= */

document.addEventListener("keydown", event => {
    if (
        event.target.id === "leadSearch" &&
        event.key === "Enter"
    ) {
        event.preventDefault();
        loadLeads();
    }

    if (
        event.key === "Escape" &&
        $("loginModal")?.classList.contains("show")
    ) {
        closeLoginModal();
    }

    if (
        event.target.classList.contains("lead-suggestion-item") &&
        (event.key === "Enter" || event.key === " ")
    ) {
        event.preventDefault();

        selectDepositLead(
            event.target.dataset.depositLeadId
        );
    }
});


/* =========================================================
   INITIALIZATION
========================================================= */

document.addEventListener("DOMContentLoaded", async () => {
    addModuleStyles();

    originalDashboardHTML = moduleRoot()?.innerHTML ?? null;

    wireTopBar();

    console.log("LeadFlow CRM JavaScript loaded.");

    console.log(
        "Navigation buttons:",
        document.querySelectorAll("[data-page]").length
    );

    console.log(
        "Login button present:",
        !!$("loginOpenBtn")
    );

    console.log(
        "Login form present:",
        !!$("loginForm")
    );

    await restoreSession();
});
