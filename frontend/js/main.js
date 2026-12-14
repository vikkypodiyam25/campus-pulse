import { getProfile, login, logout, register } from "./services/auth-service.js";
import { PROFILE_KEY, TOKEN_KEY } from "./config/api-config.js";
import { approveCampusRequest, createCampus, listCampusRequests, listCampuses, requestCampus, updateCampus } from "./services/campus-service.js";
import { getWeeklyReport, listEscalations, listUsers, removeUser, updateUser } from "./services/admin-service.js";
import { escalateReport, listReports, reviewReport } from "./services/report-service.js";
import { apiRequest } from "./services/api.js";
import {
  addComment,
  createIssue,
  getIssue,
  getIssueHistory,
  getVoteStatus,
  listCategories,
  listComments,
  listIssues,
  listMyIssues,
  reportIssue,
  mergeIssue,
  revealReporter,
  updateIssue,
  updateIssuePriority,
  updateIssueStatus,
  voteIssue,
} from "./services/issue-service.js";

const app = document.querySelector("#app");
const page = document.body.dataset.page || "landing";
const statuses = ["open", "acknowledged", "in_progress", "resolved", "closed", "merged"];
const statusTransitions = {
  open: ["acknowledged"],
  acknowledged: ["in_progress"],
  in_progress: ["resolved"],
  resolved: ["open", "closed"],
  closed: [],
  merged: [],
};

function allowedStatusOptions(current) {
  return [current, ...(statusTransitions[current] || [])];
}
const priorities = ["low", "medium", "high", "critical"];
const roleNames = { student: "Student", campus_admin: "Campus admin", org_admin: "Organization admin" };

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function nice(value = "") {
  return String(value).replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function date(value) {
  if (!value) return "—";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? "—" : new Intl.DateTimeFormat(undefined, {
    month: "short", day: "numeric", year: "numeric",
  }).format(parsed);
}

function statusPill(value) {
  return `<span class="pill status-${escapeHtml(value)}">${escapeHtml(nice(value))}</span>`;
}

function priorityPill(value) {
  return `<span class="priority priority-${escapeHtml(value)}">${escapeHtml(nice(value))}</span>`;
}

function showMessage(message, type = "error") {
  const region = app.querySelector("[data-message]");
  if (!region) return;
  region.innerHTML = message ? `<div class="notice notice-${type}" role="status">${escapeHtml(message)}</div>` : "";
}

function optionList(values, selected) {
  return values.map((value) => `<option value="${escapeHtml(value)}" ${value === selected ? "selected" : ""}>${escapeHtml(nice(value))}</option>`).join("");
}

function dashboardPath(profile) {
  if (profile.role === "org_admin") return "/pages/org-admin/dashboard.html";
  if (profile.role === "campus_admin") return "/pages/campus-admin/dashboard.html";
  return "/pages/student/dashboard.html";
}

function siteHeader(profile) {
  const links = profile.role === "student"
    ? [
      ["/pages/student/dashboard.html", "Dashboard"],
      ["/pages/student/all-issues.html", "Explore issues"],
      ["/pages/student/my-issues.html", "My reports"],
    ]
    : profile.role === "campus_admin"
      ? [
        ["/pages/campus-admin/dashboard.html", "Dashboard"],
        ["/pages/campus-admin/issue-queue.html", "Issue queue"],
      ]
      : [
        ["/pages/org-admin/dashboard.html", "Dashboard"],
        ["/pages/campus-admin/manage-issues.html", "Manage issues"],
        ["/pages/org-admin/manage-campuses.html", "Campuses"],
      ];
  const issuePath = profile.role === "student"
    ? (profile.campus_id ? "/pages/student/all-issues.html" : "/pages/student/my-issues.html")
    : profile.role === "campus_admin" ? "/pages/campus-admin/issue-queue.html" : "/pages/campus-admin/manage-issues.html";
  return `<header class="topbar">
    <a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a>
    <nav class="top-links" aria-label="Main navigation">${links.map(([href, label]) => `<a href="${href}">${label}</a>`).join("")}</nav>
    <form class="top-search" data-form="global-search" role="search" data-issue-path="${issuePath}"><label class="sr-only" for="global-issue-search">Search campus issues</label><input id="global-issue-search" name="search" type="search" placeholder="Search campus issues"><button type="submit" aria-label="Search issues">&#8981;</button></form>
    <div class="top-account"><span class="avatar">${escapeHtml((profile.name || "U").slice(0, 1).toUpperCase())}</span><span class="account-name">${escapeHtml(profile.name)}</span><button class="button button-quiet button-small" data-action="logout">Log out</button></div>
  </header>`;
}

function siteSidebar(profile, active) {
  const links = profile.role === "student"
    ? [
      ["/pages/student/dashboard.html", "Overview", "⌂"],
      ["/pages/student/all-issues.html", "Explore issues", "O"],
      ["/pages/student/my-issues.html", "My reports", "="],
      ["/pages/student/create-issue.html", "Report an issue", "+"],
      ["/pages/student/profile.html", "My profile", "○"],
    ]
    : profile.role === "campus_admin"
      ? [
        ["/pages/campus-admin/dashboard.html", "Overview", "⌂"],
        ["/pages/campus-admin/issue-queue.html", "Issue queue", "="],
        ["/pages/org-admin/manage-users.html", "Campus users", "Users"],
        ["/pages/campus-admin/manage-issues.html", "Manage issues", "O"],
        ["/pages/campus-admin/campus-reports.html", "Campus reports", "▥"],
      ]
      : [
        ["/pages/org-admin/dashboard.html", "Overview", "⌂"],
        ["/pages/campus-admin/manage-issues.html", "Manage issues", "O"],
        ["/pages/org-admin/manage-users.html", "Campus users", "♙"],
        ["/pages/org-admin/manage-campuses.html", "Campuses", "⌂"],
        ["/pages/org-admin/campus-analytics.html", "Analytics", "▥"],
        ["/pages/org-admin/escalations.html", "Escalations", ">"],
        ["/pages/org-admin/moderation.html", "Moderation", "⚑"],
      ];
  return `<aside class="sidebar"><div class="sidebar-label">WORKSPACE</div>${links.map(([href, label, icon]) =>
    `<a class="side-link ${active === href ? "active" : ""}" href="${href}"><span class="side-icon">${icon}</span>${label}</a>`
  ).join("")}<div class="sidebar-bottom"><div class="campus-note"><span class="campus-note-icon">✳</span><strong>Small fixes, big impact.</strong><p>Every report helps make campus life better.</p></div><div class="sidebar-profile"><span class="avatar">${escapeHtml((profile.name || "U").slice(0, 1).toUpperCase())}</span><div><strong>${escapeHtml(profile.name)}</strong><small>${escapeHtml(roleNames[profile.role] || nice(profile.role))}</small></div></div></div></aside>`;
}

function shell(profile, active, content) {
  app.innerHTML = `${siteHeader(profile)}<div class="app-layout">${siteSidebar(profile, active)}<main class="main-content"><div data-message></div>${content}</main></div>`;
}

function pageHeading(eyebrow, title, description, action = "") {
  return `<div class="page-heading"><div><p class="eyebrow">${escapeHtml(eyebrow)}</p><h1>${escapeHtml(title)}</h1><p class="page-description">${escapeHtml(description)}</p></div>${action}</div>`;
}

function issueCard(issue, isAdmin = false, allowSupport = false) {
  const excerpt = (issue.description || "").slice(0, 150);
  const isOrganizationWide = issue.campus_id == null;
  const statusChoices = allowedStatusOptions(issue.status).filter((value) => !(isAdmin && issue.status === "resolved" && value === "open"));
  const canUpdateStatus = statusChoices.length > 1;
  return `<article class="issue-card">
    <div class="issue-card-top">${statusPill(issue.status)}${isOrganizationWide ? `<span class="pill">Organization-wide</span>` : ""}${priorityPill(issue.priority)}${issue.is_overdue ? `<span class="pill status-closed">Overdue</span>` : ""}${issue.is_escalated ? `<span class="pill status-closed" title="${escapeHtml(issue.escalation_reason || "Escalated")}">Escalated</span>` : ""}${issue.priority_score ? `<span class="pill">Score ${Number(issue.priority_score).toFixed(1)}</span>` : ""}</div>
    <a class="issue-title" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">${escapeHtml(issue.title)}</a>
    <p class="issue-excerpt">${escapeHtml(excerpt)}${issue.description?.length > 150 ? "…" : ""}</p>
    <div class="issue-meta"><span>${escapeHtml(issue.category_name || `Category ${issue.category_id}`)}</span><span>${date(issue.created_at)}</span></div>
    ${isAdmin ? `<form class="inline-update" data-form="issue-status" data-issue-id="${escapeHtml(issue.id)}" data-current-status="${escapeHtml(issue.status)}"><label class="sr-only" for="status-${escapeHtml(issue.id)}">Change issue status</label><select id="status-${escapeHtml(issue.id)}" name="new_status" ${canUpdateStatus ? "" : "disabled"}>${optionList(statusChoices, issue.status)}</select><input name="note" aria-label="Update note" placeholder="Optional update note" ${canUpdateStatus ? "" : "disabled"}><button class="button button-small" type="submit" ${canUpdateStatus ? "" : "disabled"}>${canUpdateStatus ? "Update status" : "No further changes"}</button></form>` : ""}
    ${allowSupport ? `<div class="issue-card-actions"><a class="button button-outline button-small" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">Same issue? Open and support it</a></div>` : ""}
  </article>`;
}

function issueGrid(items, isAdmin = false, allowSupport = false) {
  if (!items.length) return `<div class="empty-state"><span class="empty-icon">✳</span><h3>No issues found</h3><p>Try changing your filters, or be the first to report an issue.</p><a class="button" href="/pages/student/create-issue.html">Report an issue</a></div>`;
  return `<div class="issue-grid">${items.map((issue) => issueCard(issue, isAdmin, allowSupport)).join("")}</div>`;
}

function renderLanding() {
  app.innerHTML = `
    <header class="landing-nav">
      <a class="brand" href="/" aria-label="Campus Pulse home">
        <span class="brand-mark">cp</span>
        <span>campus<span class="brand-light">pulse</span></span>
      </a>
      <div class="landing-links">
        <span class="landing-project-label">A student-powered campus project</span>
          <a href="/student-login/">Log in</a>
        <a class="button button-dark" href="/register.html">Join your campus <span aria-hidden="true">></span></a>
      </div>
    </header>

    <main class="landing-main">
      <section class="campus-hero">
        <div class="campus-hero-copy">
          <span class="campus-label"><span class="campus-label-mark">CP</span> A better way to care for campus</span>
          <p class="campus-kicker">NOTICE IT. REPORT IT. IMPROVE IT.</p>
          <h1>Your campus.<br>Your voice.<br><span>Real progress.</span></h1>
          <p class="campus-hero-description">One trusted place to report campus issues, bring your community together, and follow every update from your campus team.</p>
          <div class="hero-actions">
            <a class="button campus-primary-button button-large" href="/register.html">Report a campus issue <span aria-hidden="true">></span></a>
            <a class="campus-text-link" href="/student-login/">Already part of the community? Log in</a>
          </div>
          <div class="campus-proof"><span class="proof-check">OK</span><span>Built around everyday campus life: facilities, hostels, classrooms, and shared spaces.</span></div>
        </div>

        <div class="campus-hero-visual" aria-label="Campus Pulse reporting dashboard preview">
          <div class="visual-orbit visual-orbit-one"></div><div class="visual-orbit visual-orbit-two"></div>
          <div class="campus-photo-stack">
            <div class="pulse-preview-window">
              <div class="pulse-preview-top"><span class="preview-brand"><i>cp</i> Campus Pulse</span><span class="preview-campus"><b></b> Your campus</span></div>
              <div class="pulse-preview-title"><div><small>COMMUNITY OVERVIEW</small><strong>Campus, in the loop.</strong></div><span aria-hidden="true">↗</span></div>
              <div class="preview-stat-row"><div><span>Open reports</span><strong>Track issues</strong><i>View current status</i></div><div><span>Campus voice</span><strong>Support together</strong><i>Upvotes &amp; comments</i></div></div>
              <div class="preview-issue"><span class="preview-issue-icon">⌂</span><span><b>Everyday campus issues</b><small>Report · Discuss · Follow progress</small></span><em>In progress</em></div>
              <div class="preview-progress"><span></span></div><div class="preview-progress-caption"><span>Reported</span><span>Campus team update</span></div>
            </div>
            <div class="campus-photo-sticker"><span>CP</span><small>your campus<br>your community</small></div>
          </div>
          <span class="visual-note">A clearer path from report to resolution</span>        </div>
      </section>

      <section class="campus-gallery-section campus-features-section">
        <div class="campus-gallery-heading"><div><p class="eyebrow">ONE CONNECTED CAMPUS WORKSPACE</p><h2>From the first report<br>to the final update.</h2></div><p>Useful tools for students, campus administrators, and organization teams.</p></div>
        <div class="feature-card-grid">
          <article class="feature-card"><span class="feature-icon" aria-hidden="true">＋</span><small>FOR STUDENTS</small><h3>Report with confidence</h3><p>Share an issue publicly or anonymously, choose a category, and submit it directly to your own campus.</p><a href="/register.html">Create an account <span aria-hidden="true">↗</span></a></article>
          <article class="feature-card"><span class="feature-icon" aria-hidden="true">♡</span><small>FOR THE COMMUNITY</small><h3>Find and support issues</h3><p>Search and filter campus reports, add comments, upvote shared concerns, and see their full status history.</p><a href="/student-login/">Explore your workspace <span aria-hidden="true">↗</span></a></article>
          <article class="feature-card"><span class="feature-icon" aria-hidden="true">↗</span><small>FOR CAMPUS TEAMS</small><h3>Move work forward</h3><p>Review a focused issue queue, update priorities, and keep students informed as work progresses.</p><a href="/admin-login/">Admin sign in <span aria-hidden="true">↗</span></a></article>
          <article class="feature-card feature-card-wide"><span class="feature-icon" aria-hidden="true">▦</span><small>FOR ORGANIZATION ADMINS</small><h3>Manage the network</h3><p>Register campuses, review campus requests and reports, manage users, and track escalations from one workspace.</p><a href="/admin-login/">Open the admin workspace <span aria-hidden="true">↗</span></a></article>
        </div>
      </section>
      <section class="campus-quote-band"><span class="quote-mark">"</span><p>Better campus life starts when <em>every voice can be heard.</em></p><span class="quote-campus">CAMPUS PULSE · YOUR CAMPUS</span></section>

      <section class="campus-flow-section">
        <div class="campus-section-heading"><p class="eyebrow">HOW CAMPUS PULSE WORKS</p><h2>From "someone should fix this"<br>to "here's what happened."</h2><p>Every report has a clear next step, so campus concerns are easier to raise and follow.</p></div>
        <div class="campus-flow-grid">
          <article class="campus-flow-card"><span class="flow-number">01 / SPEAK UP</span><span class="flow-icon flow-report">+</span><h3>See something?</h3><p>Choose a category, add the details, and report with your name or anonymously.</p><span class="flow-doodle">01</span></article>
          <article class="campus-flow-card"><span class="flow-number">02 / COME TOGETHER</span><span class="flow-icon flow-support">heart</span><h3>Bring people in.</h3><p>Find similar reports, add context, comment, and upvote issues that affect you.</p><span class="flow-doodle">02</span></article>
          <article class="campus-flow-card"><span class="flow-number">03 / MOVE FORWARD</span><span class="flow-icon flow-track">></span><h3>Watch change happen.</h3><p>Follow status history as your campus team reviews and resolves a report.</p><span class="flow-doodle">03</span></article>
        </div>
      </section>

      <section class="campus-purpose">
        <div><p class="eyebrow">MADE FOR CAMPUS LIFE</p><h2>Small campus fixes<br>make a big difference.</h2><p>From a broken tap to a safer walkway, Campus Pulse gives students and campus teams one shared place to move issues forward.</p><a class="campus-purpose-link" href="/register.html">Be part of the change <span aria-hidden="true">></span></a></div>
        <div class="purpose-list"><div><span class="purpose-mark">01</span><span><strong>Students speak up</strong><small>Submit reports to your linked campus, publicly or anonymously.</small></span></div><div><span class="purpose-mark">02</span><span><strong>Campus teams respond</strong><small>Manage issue queues, priorities, and status updates.</small></span></div><div><span class="purpose-mark">03</span><span><strong>Everyone follows along</strong><small>Review reports, manage campuses and users, and handle escalations.</small></span></div></div>
      </section>

      <section class="bottom-cta campus-bottom-cta"><div><p class="eyebrow">YOUR CAMPUS IS A COMMUNITY</p><h2>See something? Start here.</h2><p>Make your campus voice part of the conversation.</p></div><a class="button campus-primary-button button-large" href="/register.html">Join Campus Pulse <span aria-hidden="true">></span></a></section>
    </main>

    <footer class="landing-footer"><a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><span>Campus Pulse · A clearer way to improve campus life</span><span>Campus Pulse</span></footer>`;
}
function renderAuth(kind) {
  const isLogin = kind === "login" || kind === "admin-login";
  const isAdminLogin = kind === "admin-login";
  const heading = isAdminLogin ? "Welcome back<br>to the <em>team.</em>" : isLogin ? "Welcome back<br>to your <em>community.</em>" : "Let's make<br>campus <em>better.</em>";
  const formTitle = isAdminLogin ? "Admin sign in" : isLogin ? "Log in to Campus Pulse" : "Create your account";
  const intro = isAdminLogin ? "For campus administrators and organization admins." : isLogin ? "Pick up where you left off." : "Join your campus community and make your voice count.";
  const switchLinks = isAdminLogin
    ? `<p class="auth-switch">Student? <a href="/student-login/">Go to student sign in</a></p>`
    : `<p class="auth-switch">${isLogin ? "New to Campus Pulse?" : "Already have an account?"} <a href="${isLogin ? "/register.html" : "/student-login/"}">${isLogin ? "Create an account" : "Log in"}</a></p>${kind === "login" ? `<p class="auth-switch admin-login-link">Campus team? <a href="/admin-login/">Admin sign in</a></p>` : ""}`;
  app.innerHTML = `<main class="auth-page ${isAdminLogin ? "admin-auth-page" : ""}"><section class="auth-visual"><a class="brand brand-on-dark" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><div class="auth-visual-copy"><p class="eyebrow">${isAdminLogin ? "CAMPUS TEAM WORKSPACE" : "YOUR CAMPUS, IN THE LOOP"}</p><h1>${heading}</h1><p>${isAdminLogin ? "Sign in with your campus or organization administrator account to manage reports and follow campus progress." : "Report issues, support your community, and stay connected to the improvements shaping campus life."}</p><div class="auth-decoration"><span>✳</span><span>●</span><span>></span><div></div></div><div class="auth-feature-note"><span aria-hidden="true">↗</span><strong>One shared space for campus change</strong><small>Reports · Community · Progress</small></div></div><div class="auth-foot">A little better, every day.</div></section><section class="auth-form-wrap"><a class="auth-back" href="/">← Back to home</a><div class="auth-form-card"><p class="eyebrow">${isAdminLogin ? "ADMIN ACCESS" : isLogin ? "GOOD TO SEE YOU" : "GET STARTED"}</p><h2>${formTitle}</h2><p class="form-intro">${intro}</p>${isAdminLogin ? `<div class="admin-access-note"><span>⌑</span><span><strong>Authorized admins only</strong><small>We check your account role before opening the workspace.</small></span></div>` : ""}<div data-message></div><form data-form="${kind}" class="stack-form">${isLogin ? "" : `<label>Your name<input name="name" autocomplete="name" minlength="2" maxlength="100" placeholder="e.g. Alex Morgan" required></label>`}<label>Email address<input name="email" type="email" autocomplete="email" placeholder="you@campus.edu" required></label><label>Password<span class="password-field"><input name="password" type="password" autocomplete="${isLogin ? "current-password" : "new-password"}" minlength="${isLogin ? "1" : "8"}" placeholder="${isLogin ? "Enter your password" : "At least 8 characters"}" required><button class="password-toggle" type="button" data-action="toggle-password" aria-label="Show password" aria-pressed="false">Show</button></span></label><button class="button button-dark button-full button-large" type="submit">${isAdminLogin ? "Sign in to admin workspace" : isLogin ? "Log in" : "Create account"} <span aria-hidden="true">></span></button></form>${switchLinks}<p class="auth-privacy">By continuing, you agree to use Campus Pulse respectfully and constructively.</p></div></section></main>`;
}
async function renderStudentDashboard(profile, result) {
  const noCampus = !profile.campus_id;
  const ownItems = normalizeIssueList(result).items;
  const openCount = ownItems.filter((issue) => issue.status === "open").length;
  const workingCount = ownItems.filter((issue) => issue.status === "in_progress").length;
  const resolvedCount = ownItems.filter((issue) => ["resolved", "closed"].includes(issue.status)).length;
  const totalForChart = Math.max(ownItems.length, 1);
  const progressStops = [
    `#315ee8 0% ${Math.round(openCount / totalForChart * 100)}%`,
    `#f1a34a ${Math.round(openCount / totalForChart * 100)}% ${Math.round((openCount + workingCount) / totalForChart * 100)}%`,
    `#54a875 ${Math.round((openCount + workingCount) / totalForChart * 100)}% 100%`,
  ].join(", ");
  const recent = [...ownItems].sort((a, b) => new Date(b.created_at) - new Date(a.created_at)).slice(0, 4);
  const updateGroups = await Promise.all(ownItems.slice(0, 10).map(async (issue) => ({
    issue,
    history: await getIssueHistory(issue.id).catch(() => []),
    comments: await listComments(issue.id).catch(() => []),
  })));
  const recentUpdates = [
    ...updateGroups.flatMap(({ issue, history }) => history
    .filter((entry) => entry.old_status !== null && entry.old_status !== undefined)
    .map((entry) => ({ issue, body: entry.note || `Campus team updated this report to ${nice(entry.new_status)}.`, created_at: entry.created_at, status: entry.new_status }))),
    ...updateGroups.flatMap(({ issue, comments }) => comments
      .filter((comment) => ["org_admin", "campus_admin"].includes(comment.author_role))
      .map((comment) => ({ issue, body: comment.body, created_at: comment.created_at, status: null }))),
  ].sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    .slice(0, 5);
  const updatesPanel = `<section class="section-block dashboard-updates"><div class="section-heading"><div><p class="eyebrow">CAMPUS TEAM RESPONSE</p><h2>Updates on your reports</h2></div><a class="text-link" href="/pages/student/my-issues.html">View my reports <span>&rarr;</span></a></div>${recentUpdates.length ? `<div class="update-list">${recentUpdates.map(({ issue, body, created_at, status }) => `<article class="update-item"><div><span class="pill ${status ? `status-${escapeHtml(status)}` : ""}">${status ? escapeHtml(nice(status)) : "Admin update"}</span><a href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}"><strong>${escapeHtml(issue.title)}</strong></a></div><p>${escapeHtml(body)}</p><small>${date(created_at)}</small></article>`).join("")}</div>` : `<div class="empty-state"><p>Campus team updates will show here after they review your reports.</p></div>`}</section>`;
  const firstName = (profile.name || "there").split(" ")[0];
  const action = `<a class="button button-dark" href="/pages/student/create-issue.html">Report an issue <span>&rarr;</span></a>`;
  const reportInsights = !noCampus ? `<section class="report-insights"><div class="insight-copy"><p class="eyebrow">AT A GLANCE</p><h2>Your reports, in motion</h2><p>Track what is waiting, being handled, and resolved.</p><a href="/pages/student/my-issues.html" class="text-link">Open report tracker <span>&rarr;</span></a></div><div class="insight-chart" role="img" aria-label="${openCount} open, ${workingCount} in progress, ${resolvedCount} resolved reports"><div class="insight-ring" style="--chart-stops: conic-gradient(${progressStops})"><strong>${ownItems.length}</strong><small>reports</small></div><div class="insight-legend"><span><i class="legend-open"></i>Waiting <b>${openCount}</b></span><span><i class="legend-work"></i>In progress <b>${workingCount}</b></span><span><i class="legend-done"></i>Resolved <b>${resolvedCount}</b></span></div></div></section>` : "";
  const quickActions = `<section class="dashboard-quick-actions student-actions" aria-label="Your actions"><a href="/pages/student/create-issue.html"><span class="quick-action-icon">New</span><span><strong>Report an issue</strong><small>${noCampus ? "Connect your campus before reporting" : "Tell the campus team what needs attention"}</small></span><b>&rarr;</b></a><a href="/pages/student/my-issues.html"><span class="quick-action-icon">Mine</span><span><strong>Track my reports</strong><small>See status changes and admin responses</small></span><b>&rarr;</b></a></section>`;
  const campusSetup = noCampus ? `<section class="campus-setup-card"><div class="campus-setup-icon">!</div><div class="campus-setup-copy"><p class="eyebrow">CAMPUS REQUIRED</p><h2>Link your campus before reporting</h2><p>Reports are shared with the campus you attend. Connect to an active campus or request that an admin add yours.</p><a class="button button-dark" href="/pages/student/create-issue.html">Connect campus <span>&rarr;</span></a></div></section>` : "";
  const campusRequestPanel = noCampus ? `<section class="form-panel campus-request-panel"><div class="section-heading"><div><p class="eyebrow">CAMPUS SETUP</p><h2>Request your campus</h2></div></div><p class="page-description">Enter your name and campus. An admin will review your request and add the campus to the network.</p><form class="stack-form" data-form="campus-request"><label>Your name<input name="student_name" value="${escapeHtml(profile.name || "")}" minlength="2" maxlength="100" autocomplete="name" required></label><label>Campus name<input name="campus_name" minlength="2" maxlength="150" placeholder="e.g. Dantewada Campus" required></label><label>Organization<input name="organization" maxlength="150" placeholder="e.g. NavGurukul (optional)"></label><button class="button button-dark" type="submit">Send campus request</button></form></section>` : "";
  shell(profile, "/pages/student/dashboard.html",
    `${pageHeading("STUDENT HOME", `Hi, ${escapeHtml(firstName)}.`, noCampus ? "Link your campus, send a report and follow it here." : "This is your space to report problems and follow the campus team's response.", action)}
    <section class="welcome-banner student-welcome"><div><p class="eyebrow">YOUR REPORTS</p><h2>${noCampus ? "Start with your campus." : "You report it. We'll keep you updated."}</h2><p>${noCampus ? "Connect your campus before submitting an issue." : "Check your reports, see what's being worked on and read replies from the campus team."}</p></div><div class="banner-mark">01</div></section>
    ${campusRequestPanel}
    ${noCampus ? campusSetup : `<section class="stats-grid student-stats"><article class="stat-card"><span class="stat-label">My reports</span><strong>${ownItems.length}</strong><span class="stat-foot">Saved to your account</span></article><article class="stat-card"><span class="stat-label">Waiting for review</span><strong>${openCount}</strong><span class="stat-foot">Reported to the campus team</span></article><article class="stat-card"><span class="stat-label">Being worked on</span><strong>${workingCount}</strong><span class="stat-foot">Status set by an admin</span></article><article class="stat-card"><span class="stat-label">Resolved</span><strong>${resolvedCount}</strong><span class="stat-foot">Marked complete by an admin</span></article></section>`}
    ${reportInsights}
    ${quickActions}
    ${updatesPanel}
    <section class="section-block student-reports"><div class="section-heading"><div><p class="eyebrow">YOUR ACTIVITY</p><h2>My recent reports</h2></div><a class="text-link" href="/pages/student/my-issues.html">View all my reports <span>&rarr;</span></a></div>${issueGrid(recent)}</section>`);
}

function normalizeIssueList(value) {
  if (Array.isArray(value)) return { items: value, total: value.length, page: 1, page_size: value.length || 20, total_pages: value.length ? 1 : 0 };
  if (Array.isArray(value?.items)) return { ...value, total: Number.isFinite(value.total) ? value.total : value.items.length };
  if (Array.isArray(value?.data)) return { ...value, items: value.data, total: value.total ?? value.data.length };
  if (Array.isArray(value?.results)) return { ...value, items: value.results, total: value.total ?? value.results.length };
  return { items: [], total: 0, page: 1, page_size: 20, total_pages: 0 };
}

async function renderIssuesPage(profile, mine, isAdmin) {
  const query = new URLSearchParams(location.search);
  const params = {
    status: query.get("status") || "",
    category_id: query.get("category_id") || "",
    search: query.get("search") || "",
    sort: query.get("sort") || "newest",
    page: query.get("page") || "1",
    page_size: "20",
  };
  const [rawResult, categories] = await Promise.all([
    mine
      ? listMyIssues({ status: params.status, sort: params.sort, page: 1, page_size: 100 })
      : listIssues(params),
    listCategories(),
  ]);
  const normalized = normalizeIssueList(rawResult);
  let result = normalized;
  if (mine) {
    const filtered = normalized.items.filter((issue) => {
      const matchesCategory = !params.category_id || String(issue.category_id) === params.category_id;
      const text = `${issue.title} ${issue.description}`.toLocaleLowerCase();
      const matchesSearch = !params.search || text.includes(params.search.toLocaleLowerCase());
      return matchesCategory && matchesSearch;
    });
    const pageSize = 20;
    const totalPages = Math.ceil(filtered.length / pageSize);
    const requestedPage = Math.max(Number.parseInt(params.page, 10) || 1, 1);
    const pageNumber = Math.min(requestedPage, Math.max(totalPages, 1));
    result = {
      items: filtered.slice((pageNumber - 1) * pageSize, pageNumber * pageSize),
      total: filtered.length,
      page: pageNumber,
      page_size: pageSize,
      total_pages: totalPages,
      truncated: normalized.total > normalized.items.length,
    };
  }
  const active = isAdmin
    ? (profile.role === "campus_admin" ? "/pages/campus-admin/issue-queue.html" : "/pages/campus-admin/manage-issues.html")
    : mine ? "/pages/student/my-issues.html" : "/pages/student/all-issues.html";
  const title = mine ? "My reports" : isAdmin ? "Issue queue" : "Explore issues";
  shell(profile, active, `${pageHeading(mine ? "YOUR CONTRIBUTIONS" : isAdmin ? "CAMPUS WORKSPACE" : "THE COMMUNITY", title,
    mine ? "Follow the reports you've shared and see what's changed." : "Browse reports, find what matters, and help move things forward.",
    isAdmin ? "" : `<a class="button button-dark" href="/pages/student/create-issue.html">+ Report an issue</a>`)}
    <form class="filter-bar" data-form="filters"><label class="search-field"><span aria-hidden="true">&#8981;</span><input name="search" value="${escapeHtml(params.search)}" placeholder="Search reports" aria-label="Search reports"></label><select name="status" aria-label="Filter by status"><option value="">All statuses</option>${optionList(statuses, params.status)}</select><select name="category_id" aria-label="Filter by category"><option value="">All categories</option>${categories.map((category) => `<option value="${category.id}" ${String(category.id) === params.category_id ? "selected" : ""}>${escapeHtml(category.name)}</option>`).join("")}</select><select name="sort" aria-label="Sort reports">${optionList(["newest", "oldest", "priority"], params.sort)}</select><button class="button button-dark" type="submit">Apply</button>${location.search ? `<a class="button button-outline" href="${escapeHtml(location.pathname)}">Clear</a>` : ""}</form>
    ${result.truncated ? `<div class="notice notice-warning">Showing the latest 100 of your reports. Search and category filters apply to these results.</div>` : ""}
    <div class="results-line"><span><strong>${result.total}</strong> ${result.total === 1 ? "report" : "reports"}</span><span>Page ${result.page} of ${Math.max(result.total_pages, 1)}</span></div>
    ${issueGrid(result.items, isAdmin, !isAdmin && !mine)}
    ${result.total_pages > 1 ? `<div class="pagination">${result.page > 1 ? `<a class="button button-outline" href="?${new URLSearchParams({ ...params, page: String(result.page - 1) })}">← Previous</a>` : "<span></span>"}${result.page < result.total_pages ? `<a class="button button-outline" href="?${new URLSearchParams({ ...params, page: String(result.page + 1) })}">Next →</a>` : ""}</div>` : ""}`);
}

async function renderCreateIssue(profile) {
  const categories = await listCategories();
  const campuses = profile.campus_id ? [] : await listCampuses(true);
  const campusSetup = profile.campus_id ? "" : campuses.length
    ? `<section class="campus-setup-card"><div class="campus-setup-icon" aria-hidden="true">!</div><div class="campus-setup-copy"><p class="eyebrow">CAMPUS SETUP</p><h2>Choose your campus before reporting</h2><p>Reports are shared with the campus you attend. Connect your account to your own campus to submit an issue.</p><form class="inline-update" data-form="assign-campus"><label class="sr-only" for="campus-link-select">Campus</label><select id="campus-link-select" name="campus_id" required><option value="">Choose your campus</option>${campuses.map((campus) => `<option value="${escapeHtml(campus.id)}">${escapeHtml(campus.name)}${campus.organization ? ` — ${campus.organization}` : ""}</option>`).join("")}</select><button class="button button-dark" type="submit">Connect campus</button></form></div></section>`
    : `<section class="campus-setup-card"><div class="campus-setup-icon" aria-hidden="true">!</div><div class="campus-setup-copy"><p class="eyebrow">CAMPUS REQUIRED</p><h2>No active campus is listed yet</h2><p>Request your campus below. You can submit an issue after an admin adds it and you connect your account.</p><form class="inline-update campus-request-form" data-form="campus-request"><input type="hidden" name="student_name" value="${escapeHtml(profile.name || "Student")}"><label class="sr-only" for="requested-campus-name">Your campus name</label><input id="requested-campus-name" name="campus_name" minlength="2" maxlength="150" placeholder="Type your campus name" required><button class="button button-dark" type="submit">Send campus request</button></form><small class="campus-request-note">An admin will review your request before students can select it.</small></div></section>`;
  shell(profile, "/pages/student/create-issue.html", `${pageHeading("SHARE WHAT NEEDS ATTENTION", "Report an issue", "A clear report helps your campus team understand what is going on.")}
    ${campusSetup}
    ${!profile.campus_id && campuses.length ? `<section class="campus-setup-card campus-request-card"><div class="campus-setup-copy"><p class="eyebrow">CAMPUS NOT LISTED?</p><h2>Request your campus</h2><p>Type the name your campus uses. An admin will review it before adding it to the list.</p><form class="inline-update campus-request-form" data-form="campus-request"><input type="hidden" name="student_name" value="${escapeHtml(profile.name || "Student")}"><label class="sr-only" for="requested-campus-name-extra">Your campus name</label><input id="requested-campus-name-extra" name="campus_name" minlength="2" maxlength="150" placeholder="Type your campus name" required><button class="button button-dark" type="submit">Send campus request</button></form></div></section>` : ""}
    ${profile.campus_id ? `<div class="notice notice-info duplicate-help">Already see this problem? <a href="/pages/student/all-issues.html">Browse campus reports and support the existing report</a> so your campus team can focus on one shared issue.</div>` : ""}
    ${!categories.length ? `<div class="notice notice-warning">Report categories are not configured yet. Refresh this page after the backend migration completes.</div>` : profile.campus_id ? `<section class="form-panel"><div class="section-heading"><div><p class="eyebrow">NEW REPORT</p><h2>Tell us what needs attention</h2></div></div><form class="stack-form" data-form="create-issue"><label>Issue title<input name="title" minlength="5" maxlength="120" placeholder="A short, clear summary" required><small>5 to 120 characters</small></label><label>Category<select name="category_id" required><option value="">Choose a category</option>${categories.map((category) => `<option value="${escapeHtml(category.id)}">${escapeHtml(category.name)}</option>`).join("")}</select></label><label>What is happening?<textarea name="description" rows="7" minlength="10" maxlength="2000" placeholder="Share details that can help your campus team address this." required></textarea><small>10 to 2,000 characters</small></label><label class="check-row"><input type="checkbox" name="is_anonymous"><span><strong>Submit anonymously</strong><small>Your name will not be shown on this report.</small></span></label><div class="form-actions"><a class="button button-outline" href="/pages/student/dashboard.html">Cancel</a><button class="button button-dark" type="submit">Submit report <span>&gt;</span></button></div></form></section>` : `<section class="form-panel"><div class="section-heading"><div><p class="eyebrow">CAMPUS REQUIRED</p><h2>Connect your campus first</h2></div></div><p class="page-description">You can report an issue after your account is linked to your own campus. Choose a campus above or request that an admin add it.</p></section>`}`);

}

async function renderIssueDetail(profile) {
  const id = new URLSearchParams(location.search).get("id");
  if (!id || !/^\d+$/.test(id)) throw new Error("A valid issue ID is required.");
  const [issue, comments, history, vote] = await Promise.all([
    getIssue(id),
    listComments(id),
    getIssueHistory(id),
    getVoteStatus(id).catch(() => null),
  ]);
  const admin = profile.role !== "student";
  const canEdit = issue.is_reporter && issue.status === "open";
  const canReopen = issue.can_reopen;
  const issueStatusOptions = allowedStatusOptions(issue.status).filter((value) => !(admin && issue.status === "resolved" && value === "open"));
  shell(profile, admin ? "/pages/campus-admin/issue-queue.html" : "/pages/student/all-issues.html", `<a class="back-link" href="${admin ? "/pages/campus-admin/issue-queue.html" : "/pages/student/all-issues.html"}">← Back to reports</a>
    ${issue.first_response_overdue ? `<div class="notice notice-warning">No staff first response within the 24-hour target.</div>` : issue.resolve_overdue ? `<div class="notice notice-warning">This issue is past its resolution target.</div>` : ""}
    <article class="detail-card"><div class="detail-top">${statusPill(issue.status)}${priorityPill(issue.priority)}${issue.is_overdue ? `<span class="pill status-closed">Overdue</span>` : ""}${issue.is_escalated ? `<span class="pill status-closed" title="${escapeHtml(issue.escalation_reason || "Escalated")}">Escalated</span>` : ""}${issue.priority_score ? `<span class="pill">Priority score ${Number(issue.priority_score).toFixed(1)}</span>` : ""}<span class="detail-date">Reported ${date(issue.created_at)}</span></div><p class="eyebrow">${escapeHtml(issue.category_name || "CAMPUS REPORT")}</p><h1>${escapeHtml(issue.title)}</h1><p class="detail-description">${escapeHtml(issue.description)}</p><div class="detail-footer"><span>${issue.campus_id == null ? "Organization-wide report" : issue.is_anonymous ? "Submitted anonymously" : "Community report"}</span><div class="detail-actions">${issue.campus_id != null ? `<button class="button button-outline" type="button" data-action="share-issue" data-share-title="${escapeHtml(issue.title)}">Share</button>` : ""}${canEdit ? `<button class="button button-outline" type="button" data-action="toggle-edit">Edit report</button>` : ""}<button class="button ${vote?.has_upvoted ? "button-voted" : "button-outline"}" data-action="vote" data-issue-id="${escapeHtml(issue.id)}">${vote?.has_upvoted ? "&#9829; Supported" : "&#9825; Support this"} <span data-vote-count>${vote?.total_upvotes ?? "&#8212;"}</span></button></div></div></article>
    ${canEdit ? `<section class="form-panel edit-issue-panel" data-edit-panel hidden><div class="section-heading"><div><p class="eyebrow">YOUR REPORT</p><h2>Edit report</h2></div></div><form class="stack-form" data-form="edit-issue" data-issue-id="${escapeHtml(issue.id)}"><label>Title<input name="title" value="${escapeHtml(issue.title)}" minlength="5" maxlength="120" required></label><label>Description<textarea name="description" rows="6" minlength="10" maxlength="2000" required>${escapeHtml(issue.description)}</textarea></label><div class="form-actions"><button class="button button-outline" type="button" data-action="toggle-edit">Cancel</button><button class="button button-dark" type="submit">Save changes</button></div></form></section>` : ""}
    ${admin ? `<section class="form-panel admin-controls"><div class="section-heading"><div><p class="eyebrow">CAMPUS TEAM</p><h2>Update this report</h2></div></div><form class="inline-update" data-form="issue-status" data-issue-id="${escapeHtml(issue.id)}" data-current-status="${escapeHtml(issue.status)}"><select name="new_status" aria-label="New status" ${issueStatusOptions.length > 1 ? "" : "disabled"}>${optionList(issueStatusOptions, issue.status)}</select><input name="note" aria-label="Update note" placeholder="Optional update note" ${issueStatusOptions.length > 1 ? "" : "disabled"}><button class="button button-dark" type="submit" ${issueStatusOptions.length > 1 ? "" : "disabled"}>${issueStatusOptions.length > 1 ? "Save status" : "No further changes"}</button></form><form class="inline-update" data-form="issue-priority" data-issue-id="${escapeHtml(issue.id)}"><select name="priority" aria-label="Priority">${optionList(priorities, issue.priority)}</select><button class="button button-outline" type="submit">Update priority</button></form><form class="inline-update" data-form="merge-issue" data-issue-id="${escapeHtml(issue.id)}"><label>Duplicate target issue ID<input name="target_id" type="number" min="1" required></label><button class="button button-outline" type="submit">Merge duplicate</button></form>${profile.role === "org_admin" && issue.is_anonymous ? `<form class="inline-update" data-form="reveal-reporter" data-issue-id="${escapeHtml(issue.id)}"><input name="reason" minlength="10" placeholder="Reason to reveal reporter (10+ characters)" required><button class="button button-outline" type="submit">Reveal reporter</button></form>` : ""}</section>` : ""}
    ${canReopen ? `<section class="form-panel"><p class="page-description">If the issue was not fully resolved, you can reopen it within 7 days of the resolution.</p><form class="inline-update" data-form="issue-status" data-issue-id="${escapeHtml(issue.id)}"><input type="hidden" name="new_status" value="open"><button class="button button-outline" type="submit">Reopen this issue</button></form></section>` : ""}
    <div class="detail-columns"><section class="form-panel"><div class="section-heading"><div><p class="eyebrow">${admin ? "CAMPUS TEAM" : "KEEP IT CONSTRUCTIVE"}</p><h2>${admin ? "Updates for the reporter" : "Conversation"} <span class="count-badge">${comments.length}</span></h2></div></div>${issue.status !== "closed" ? `<form class="comment-form" data-form="comment" data-issue-id="${escapeHtml(issue.id)}"><label class="sr-only" for="comment-body">Write an update</label><textarea id="comment-body" name="body" maxlength="1000" rows="3" placeholder="${admin ? "Tell the student what is happening with this report…" : "Add a helpful thought or update…"}" required></textarea>${admin ? `<label class="check-row"><input type="checkbox" name="is_internal"><span><strong>Internal staff note</strong><small>Only staff in scope can see this note.</small></span></label>` : ""}<button class="button button-dark" type="submit">${admin ? "Post update" : "Post comment"}</button></form>` : `<p class="muted-copy">This issue is closed. Comments are disabled.</p>`}<div class="comment-list">${comments.length ? comments.map((comment) => `<article class="comment-item"><div class="comment-avatar">✳</div><div>${["org_admin", "campus_admin"].includes(comment.author_role) ? `<strong class="comment-label">Admin update</strong>` : ""}${comment.is_internal ? `<strong class="comment-label">Internal staff note</strong>` : ""}<p>${escapeHtml(comment.body)}</p><small>${date(comment.created_at)}</small>${!admin && !comment.is_internal ? `<details class="report-panel"><summary>Report comment</summary><form class="stack-form" data-form="report-comment" data-comment-id="${escapeHtml(comment.id)}"><label>Reason<select name="reason" required><option value="">Choose a reason</option><option>Spam</option><option>Harassment</option><option>Inappropriate content</option><option>Other</option></select></label><label>Details<textarea name="description" maxlength="1000" rows="2" placeholder="Optional context"></textarea></label><button class="button button-outline" type="submit">Send report</button></form></details>` : ""}</div></article>`).join("") : `<p class="muted-copy">No updates yet. Admin notes will appear here for the reporter.</p>`}</div></section>
    <aside class="detail-aside"><section class="form-panel"><p class="eyebrow">STATUS HISTORY</p><div class="timeline">${history.length ? history.map((entry) => `<div class="timeline-item"><span class="timeline-dot"></span><div><strong>${escapeHtml(nice(entry.new_status))}</strong><small>${date(entry.created_at)}</small>${entry.note ? `<p>${escapeHtml(entry.note)}</p>` : ""}</div></div>`).join("") : `<p class="muted-copy">No status updates yet.</p>`}</div></section><details class="report-panel"><summary>Report inappropriate content</summary><form class="stack-form" data-form="report-issue" data-issue-id="${escapeHtml(issue.id)}"><label>Reason<select name="reason" required><option value="">Choose a reason</option><option>Spam</option><option>Harassment</option><option>Inappropriate content</option><option>Other</option></select></label><label>Details<textarea name="description" maxlength="1000" rows="3" placeholder="Optional context"></textarea></label><button class="button button-outline" type="submit">Send report</button></form></details></aside></div>`);
}

async function renderProfile(profile) {
  let campus = null;
  let campuses = [];
  if (profile.campus_id) {
    try { campus = await apiRequest(`/api/campuses/${profile.campus_id}`); } catch { campus = null; }
  } else {
    campuses = (await listCampuses()).filter((item) => item.is_active);
  }
  const campusSetup = !profile.campus_id
    ? `<section class="campus-setup-card"><div class="campus-setup-icon" aria-hidden="true">!</div><div class="campus-setup-copy"><p class="eyebrow">CAMPUS CONNECTION</p><h2>${campuses.length ? "Connect your campus" : "No campus is available yet"}</h2>${campuses.length
      ? `<p>Select the campus you attend. New reports will be shared with that campus.</p><form class="inline-update" data-form="assign-campus"><label class="sr-only" for="profile-campus-select">Choose your campus</label><select id="profile-campus-select" name="campus_id" required><option value="">Choose your campus</option>${campuses.map((item) => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name)}${item.organization ? ` — ${escapeHtml(item.organization)}` : ""}</option>`).join("")}</select><button class="button button-dark" type="submit">Connect campus</button></form>`
      : `<p>You can submit reports after an organization administrator adds your campus and you connect your account.</p><button class="button button-outline" type="button" data-action="retry">Refresh campus list</button>`}</div></section>`
    : `<div class="notice notice-success">Your account is linked to ${escapeHtml(campus?.name || `campus #${profile.campus_id}`)}. You can submit and share campus reports.</div>`;
  shell(profile, "/pages/student/profile.html", `${pageHeading("ACCOUNT", "My profile", "Your Campus Pulse account details.")}
    <section class="profile-card"><div class="profile-avatar">${escapeHtml((profile.name || "U").slice(0, 1).toUpperCase())}</div><div><p class="eyebrow">PROFILE DETAILS</p><h2>${escapeHtml(profile.name)}</h2><span class="pill">${escapeHtml(roleNames[profile.role] || nice(profile.role))}</span></div><dl class="profile-details"><div><dt>Email</dt><dd>${escapeHtml(profile.email)}</dd></div><div><dt>Campus</dt><dd>${escapeHtml(campus?.name || (profile.campus_id ? `Campus #${profile.campus_id}` : "Not linked"))}</dd></div><div><dt>Account status</dt><dd>${profile.is_active ? "Active" : "Inactive"}</dd></div></dl></section>
    ${campusSetup}`);
}

async function renderAdminDashboard(profile) {
  if (profile.role === "org_admin") {
    const [summary, campuses, issueResult, pendingReports, users] = await Promise.all([
      apiRequest("/admin/dashboard"),
      listCampuses(),
      listIssues({ page_size: 100, sort: "newest" }),
      listReports().catch(() => []),
      listUsers(),
    ]);
    const issues = issueResult.items || [];
    const openIssues = issues.filter((issue) => ["open", "in_progress"].includes(issue.status)).length;
    const resolvedIssues = issues.filter((issue) => ["resolved", "closed"].includes(issue.status)).length;
    const campusById = new Map(campuses.map((campus) => [campus.id, campus]));
    const latestIssues = [...issues].sort((a, b) => new Date(b.created_at) - new Date(a.created_at)).slice(0, 4);
    const action = `<a class="button button-outline" href="/pages/org-admin/dashboard.html">Refresh dashboard</a><a class="button button-dark" href="/pages/org-admin/manage-campuses.html">Manage campuses</a>`;
    const campusCards = campuses.map((campus) => {
      const campusUsers = users.filter((user) => user.campus_id === campus.id);
      const signIns = campusUsers.reduce((total, user) => total + (user.login_count || 0), 0);
      return `<article class="campus-card"><span class="campus-symbol">Campus</span><h3>${escapeHtml(campus.name)}</h3><p>${escapeHtml(campus.organization || "Campus community")}</p><div class="campus-user-summary"><strong>${campusUsers.length} accounts</strong><span>${campusUsers.filter((user) => user.is_active).length} active · ${signIns} sign-ins</span></div><span class="campus-status">${campus.is_active ? "Active" : "Inactive"}</span></article>`;
    }).join("");
    const accountRows = users.map((user) => `<div class="admin-account-row"><span class="account-id">#${escapeHtml(user.id)}</span><span class="admin-account-main"><strong>${escapeHtml(user.name)}</strong><small>${escapeHtml(user.email)} · ${escapeHtml(campusById.get(user.campus_id)?.name || "No campus linked")}</small></span><span class="pill">${escapeHtml(roleNames[user.role] || nice(user.role))}</span><span class="pill ${user.is_active ? "status-resolved" : "status-closed"}">${user.is_active ? "Active" : "Inactive"}</span></div>`).join("");
    const totalSignIns = users.reduce((total, user) => total + (user.login_count || 0), 0);
    const recentSignIns = users.filter((user) => user.last_login_at && Date.now() - new Date(user.last_login_at).getTime() <= 7 * 24 * 60 * 60 * 1000).length;
    const issueCards = latestIssues.map((issue) => `<article class="issue-card"><div class="issue-card-top">${statusPill(issue.status)}${priorityPill(issue.priority)}</div><a class="issue-title" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">${escapeHtml(issue.title)}</a><p class="issue-excerpt">${escapeHtml(campusById.get(issue.campus_id)?.name || `Campus ${issue.campus_id}`)} ? ${escapeHtml(issue.category_name || `Category ${issue.category_id}`)}</p><div class="issue-meta"><span>${date(issue.created_at)}</span><a class="text-link" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">Open report ?</a></div></article>`).join("");
    const reportCards = pendingReports.slice(0, 3).map((report) => `<article class="issue-card"><div class="issue-card-top"><span class="pill">Report #${report.id}</span><span class="pill status-open">Pending</span></div><h3>${report.issue_id ? `Issue #${report.issue_id}` : `Comment #${report.comment_id}`}</h3><p class="issue-excerpt"><strong>${escapeHtml(report.reason)}</strong>${report.description ? ` &middot; ${escapeHtml(report.description)}` : ""}</p><div class="issue-meta"><span>${date(report.created_at)}</span><a class="text-link" href="/pages/org-admin/moderation.html">Review &rarr;</a></div></article>`).join("");
    shell(profile, "/pages/org-admin/dashboard.html", `${pageHeading("ORGANIZATION", "Organization overview", "A live view of reports and activity across your campus network.", action)}
      <section class="welcome-banner"><div><p class="eyebrow">CAMPUS PULSE CONTROL ROOM</p><h2>Your campus network, at a glance.</h2><p>Review live activity, support campus teams and handle community reports.</p></div><div class="banner-mark">?</div></section>
      <section class="stats-grid admin-overview-grid"><article class="stat-card"><span class="stat-label">Registered accounts</span><strong>${users.length}</strong><span class="stat-foot">${users.filter((user) => user.is_active).length} active accounts</span></article><article class="stat-card"><span class="stat-label">Sign-ins recorded</span><strong>${totalSignIns}</strong><span class="stat-foot">${recentSignIns} accounts signed in this week</span></article><article class="stat-card"><span class="stat-label">Campuses</span><strong>${campuses.length}</strong><span class="stat-foot">${users.filter((user) => user.campus_id == null).length} accounts not linked to a campus</span></article><article class="stat-card"><span class="stat-label">All campus reports</span><strong>${summary.total_issues}</strong><span class="stat-foot">${summary.pending_reports} items awaiting review</span></article></section>
      <section class="dashboard-quick-actions" aria-label="Organization actions"><a href="/pages/campus-admin/manage-issues.html"><span class="quick-action-icon">Queue</span><span><strong>Manage all issues</strong><small>Search reports and update status or priority</small></span><b>&rarr;</b></a><a href="/pages/org-admin/manage-campuses.html"><span class="quick-action-icon">Campuses</span><span><strong>Campus network</strong><small>Add or update campus records</small></span><b>&rarr;</b></a><a href="/pages/org-admin/moderation.html"><span class="quick-action-icon">Review</span><span><strong>Review flagged content</strong><small>${summary.pending_reports} reports awaiting moderation</small></span><b>&rarr;</b></a><a href="/pages/org-admin/escalations.html"><span class="quick-action-icon">Escalate</span><span><strong>Escalate a report</strong><small>Flag a pending report for urgent attention</small></span><b>&rarr;</b></a><a href="/pages/org-admin/campus-analytics.html"><span class="quick-action-icon">Insights</span><span><strong>Organization insights</strong><small>See campus, category and status trends</small></span><b>&rarr;</b></a></section>
      <section class="stats-grid admin-workload-stats"><article class="stat-card"><span class="stat-label">Open or in progress</span><strong>${openIssues}</strong><span class="stat-foot">From latest ${issues.length} loaded reports</span></article><article class="stat-card"><span class="stat-label">Resolved or closed</span><strong>${resolvedIssues}</strong><span class="stat-foot">From latest ${issues.length} loaded reports</span></article><article class="stat-card"><span class="stat-label">Issue records</span><strong>${issueResult.total ?? issues.length}</strong><span class="stat-foot">${issueResult.total > issues.length ? "Activity previews use the latest 100" : "All issues loaded"}</span></article></section>
      <section class="section-block"><div class="section-heading"><div><p class="eyebrow">LIVE ACTIVITY</p><h2>Latest campus issues</h2></div><a class="text-link" href="/pages/campus-admin/manage-issues.html">Open issue workspace ?</a></div>${issueCards ? `<div class="issue-grid">${issueCards}</div>` : `<div class="empty-state"><h3>No issues yet</h3><p>New campus reports will appear here after students submit them.</p></div>`}</section>
      <section class="section-block"><div class="section-heading"><div><p class="eyebrow">ACCOUNT ACTIVITY BY CAMPUS</p><h2>Campus network <span class="count-badge">${campuses.length}</span></h2></div><a class="text-link" href="/pages/org-admin/manage-users.html">Open account directory ?</a></div><div class="campus-grid">${campusCards || `<div class="empty-state"><p>No campuses yet. Add one from campus management.</p></div>`}</div></section>
      <section class="section-block"><div class="section-heading"><div><p class="eyebrow">REGISTERED USERS</p><h2>Account IDs <span class="count-badge">${users.length}</span></h2></div><a class="text-link" href="/pages/org-admin/manage-users.html">Manage accounts &rarr;</a></div><div class="admin-account-list">${accountRows || `<p class="muted-copy">No registered accounts yet.</p>`}</div></section>
      <section class="section-block"><div class="section-heading"><div><p class="eyebrow">MODERATION INBOX</p><h2>Pending reports <span class="count-badge">${pendingReports.length}</span></h2></div><a class="text-link" href="/pages/org-admin/moderation.html">Open moderation &rarr;</a></div>${reportCards ? `<div class="issue-grid">${reportCards}</div>` : `<div class="empty-state"><h3>Moderation is clear</h3><p>New community flags will appear here when submitted.</p></div>`}</section>`);
    return;
  }

  if (profile.role === "campus_admin") {
    await renderCampusAdminDashboard(profile);
    return;
  }
  window.location.href = "/student/dashboard/";
}

async function renderCampusAdminDashboard(profile) {
  const campusName = profile.campus_id ? `Campus #${profile.campus_id}` : "your campus";
  const [allIssues, openIssues, workingIssues, resolvedIssues, users] = profile.campus_id
    ? await Promise.all([
      listIssues({ page_size: 6, sort: "newest" }),
      listIssues({ status: "open", page_size: 5, sort: "priority" }),
      listIssues({ status: "in_progress", page_size: 1 }),
      listIssues({ status: "resolved", page_size: 1 }),
      listUsers().catch(() => []),
    ])
    : [{ items: [], total: 0 }, { total: 0 }, { total: 0 }, { total: 0 }, []];
  const campusIssues = allIssues.items || [];
  const waiting = openIssues.items || [];
  const signIns = users.reduce((count, user) => count + (user.login_count || 0), 0);
  const lastWeek = users.filter((user) => user.last_login_at && Date.now() - new Date(user.last_login_at).getTime() <= 7 * 86400000).length;
  const issueCard = (issue) => `<article class="issue-card admin-queue-card"><div class="issue-card-top">${statusPill(issue.status)}${priorityPill(issue.priority)}</div><a class="issue-title" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">${escapeHtml(issue.title)}</a><p class="issue-excerpt">${escapeHtml(issue.category_name || `Category ${issue.category_id}`)} · Reported ${date(issue.created_at)}</p><div class="admin-queue-footer"><span>Report #${escapeHtml(issue.id)}</span><a class="button button-small" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">Review and reply</a></div></article>`;
  const people = users.slice().sort((a, b) => new Date(b.last_login_at || 0) - new Date(a.last_login_at || 0));
  shell(profile, "/pages/campus-admin/dashboard.html", `${pageHeading("CAMPUS ADMIN", "Campus control room", "Review reports, reply to students and manage accounts for ${campusName}.", `<a class="button button-dark" href="/pages/campus-admin/issue-queue.html">Open issue queue <span>&rarr;</span></a>`)}
    ${profile.campus_id ? "" : `<div class="notice notice-warning">This admin account is not connected to a campus, so there are no campus records to show. Ask an organization admin to assign a campus.</div>`}
    <section class="welcome-banner admin-welcome"><div><p class="eyebrow">CAMPUS WORKSPACE</p><h2>Reports come in here. Your team moves them forward.</h2><p>Review each report, post an update for the student, and mark it resolved when the work is done.</p><div class="admin-welcome-actions"><a class="button button-light" href="/pages/campus-admin/issue-queue.html">Review reports</a><a class="admin-welcome-link" href="/pages/org-admin/manage-users.html">Manage campus accounts <span>&rarr;</span></a></div></div><div class="admin-welcome-mark" aria-hidden="true">CP</div></section>
    <section class="stats-grid admin-overview-grid admin-metrics"><article class="stat-card metric-open"><span class="stat-label">Waiting for review</span><strong>${openIssues.total || 0}</strong><span class="stat-foot">Reports not started</span></article><article class="stat-card metric-progress"><span class="stat-label">Being worked on</span><strong>${workingIssues.total || 0}</strong><span class="stat-foot">Updates can be posted</span></article><article class="stat-card metric-resolved"><span class="stat-label">Resolved</span><strong>${resolvedIssues.total || 0}</strong><span class="stat-foot">Marked complete</span></article><article class="stat-card metric-accounts"><span class="stat-label">Campus accounts</span><strong>${users.length}</strong><span class="stat-foot">${users.filter((user) => user.is_active).length} active · ${signIns} sign-ins</span></article></section>
    <div class="admin-dashboard-columns"><section class="section-block admin-section"><div class="section-heading"><div><p class="eyebrow">ACTION NEEDED</p><h2>Review campus reports</h2><p>Open a report to change its status or post a note to its student.</p></div><a class="text-link" href="/pages/campus-admin/issue-queue.html">Full issue queue &rarr;</a></div>${waiting.length ? `<div class="admin-queue-list">${waiting.slice(0, 5).map(issueCard).join("")}</div>` : `<div class="empty-state"><h3>Nothing waiting for review</h3><p>New student reports will appear here.</p></div>`}</section>
    <aside class="admin-side-column"><section class="admin-activity-card"><div class="section-heading"><div><p class="eyebrow">CAMPUS ACTIVITY</p><h2>People and sign-ins</h2></div><a class="text-link" href="/pages/org-admin/manage-users.html">All accounts &rarr;</a></div><div class="admin-activity-numbers"><strong>${users.length}<small>accounts</small></strong><strong>${lastWeek}<small>signed in this week</small></strong></div>${people.length ? `<div class="admin-people-list">${people.map((user) => `<div class="admin-person"><span class="avatar">${escapeHtml((user.name || "U").slice(0, 1).toUpperCase())}</span><span><strong>${escapeHtml(user.name)}</strong><small>Account #${escapeHtml(user.id)} · ${escapeHtml(user.email)}</small></span><b>${user.login_count || 0}</b></div>`).join("")}</div>` : `<p class="muted-copy">No campus accounts are available.</p>`}<a class="button button-outline button-full" href="/pages/org-admin/manage-users.html">Manage campus accounts</a></section>
      <section class="admin-side-note"><span class="quick-action-icon">Done</span><div><strong>When work is complete</strong><p>Open the report, set its status to Resolved and leave a note so the student knows what changed.</p></div></section></aside></div>
    <section class="section-block admin-section"><div class="section-heading"><div><p class="eyebrow">CAMPUS REPORTS</p><h2>Latest activity</h2></div><span class="pill">${allIssues.total || 0} total</span></div>${campusIssues.length ? `<div class="issue-grid">${campusIssues.map(issueCard).join("")}</div>` : `<div class="empty-state"><h3>No reports yet</h3><p>Student reports for this campus will appear here.</p></div>`}</section>`);
}

async function renderAnalyticsPage(profile, isOrganization = false) {
  const [issueResult, campuses] = await Promise.all([
    listIssues({ page_size: 100, sort: "newest" }),
    isOrganization ? listCampuses() : Promise.resolve([]),
  ]);
  const issues = issueResult.items || [];
  const openCount = issues.filter((issue) => ["open", "in_progress"].includes(issue.status)).length;
  const resolvedCount = issues.filter((issue) => ["resolved", "closed"].includes(issue.status)).length;
  const criticalCount = issues.filter((issue) => issue.priority === "critical").length;
  const statusCounts = statuses.map((value) => ({
    label: nice(value), value: issues.filter((issue) => issue.status === value).length,
    className: value,
  }));
  const categories = Object.entries(issues.reduce((counts, issue) => {
    const label = issue.category_name || `Category ${issue.category_id}`;
    counts[label] = (counts[label] || 0) + 1;
    return counts;
  }, {})).sort((a, b) => b[1] - a[1]).slice(0, 6);
  const campusNames = new Map(campuses.map((campus) => [campus.id, campus.name]));
  const campusCounts = isOrganization
    ? Object.entries(issues.reduce((counts, issue) => {
      const label = campusNames.get(issue.campus_id) || `Campus ${issue.campus_id}`;
      counts[label] = (counts[label] || 0) + 1;
      return counts;
    }, {})).sort((a, b) => b[1] - a[1]).slice(0, 6)
    : [];
  const week = Array.from({ length: 7 }, (_, index) => {
    const day = new Date();
    day.setHours(0, 0, 0, 0);
    day.setDate(day.getDate() - (6 - index));
    const next = new Date(day);
    next.setDate(next.getDate() + 1);
    return {
      label: new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(day),
      value: issues.filter((issue) => {
        const created = new Date(issue.created_at);
        return created >= day && created < next;
      }).length,
    };
  });
  const maxCategory = Math.max(1, ...categories.map(([, count]) => count));
  const maxCampus = Math.max(1, ...campusCounts.map(([, count]) => count));
  const maxWeek = Math.max(1, ...week.map((day) => day.value));
  const active = isOrganization ? "/pages/org-admin/campus-analytics.html" : "/pages/campus-admin/campus-reports.html";
  const title = isOrganization ? "Campus analytics" : "Campus reports";
  const eyebrow = isOrganization ? "ORGANIZATION" : "CAMPUS ADMIN";
  const barList = (rows, max) => rows.length
    ? rows.map(([label, count]) => `<div class="analytics-row"><div class="analytics-row-label"><span>${escapeHtml(label)}</span><strong>${count}</strong></div><div class="analytics-track"><span style="--bar-width:${Math.max(4, Math.round(count / max * 100))}%"></span></div></div>`).join("")
    : `<p class="muted-copy">No issue data to chart yet.</p>`;
  const trend = week.map((day) => `<div class="trend-day"><strong>${day.value}</strong><span class="trend-track"><i style="--bar-height:${Math.max(5, Math.round(day.value / maxWeek * 100))}%"></i></span><small>${escapeHtml(day.label)}</small></div>`).join("");
  const monday = new Date();
  monday.setHours(0, 0, 0, 0);
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
  const weekStart = `${monday.getFullYear()}-${String(monday.getMonth() + 1).padStart(2, "0")}-${String(monday.getDate()).padStart(2, "0")}`;
  const weeklyControls = `<section class="form-panel"><div class="section-heading"><div><p class="eyebrow">WEEKLY SERVICE REPORT</p><h2>Campus response performance</h2></div></div><form class="inline-update" data-form="weekly-report">${isOrganization ? `<label>Campus<select name="campus_id" required><option value="">Choose a campus</option>${campuses.filter((campus) => campus.is_active).map((campus) => `<option value="${campus.id}">${escapeHtml(campus.name)}</option>`).join("")}</select></label>` : `<input type="hidden" name="campus_id" value="${profile.campus_id}">`}<label>Week starting Monday<input name="week_start" type="date" value="${weekStart}" required></label><button class="button button-dark" type="submit">Load report</button></form><div data-weekly-output aria-live="polite"></div></section>`;
  shell(profile, active, `${pageHeading(eyebrow, title,
    isOrganization ? "A live snapshot of reports across your campus network." : "A live snapshot of reports for your campus.",
    `<a class="button button-dark" href="${isOrganization ? "/pages/campus-admin/manage-issues.html" : "/pages/campus-admin/issue-queue.html"}">Open issue queue <span aria-hidden="true">&#8599;</span></a>`)}
    ${issueResult.total > issues.length ? `<div class="notice notice-warning">Charts use the latest ${issues.length} issues. The total issue count includes all reports.</div>` : ""}
    <section class="stats-grid analytics-stats"><article class="stat-card"><span class="stat-label">Total reports</span><strong>${issueResult.total}</strong><span class="stat-foot">Across ${isOrganization ? `${campuses.length} campuses` : "your campus"}</span></article><article class="stat-card"><span class="stat-label">Open or in progress</span><strong>${openCount}</strong><span class="stat-foot">In the latest ${issues.length} reports</span></article><article class="stat-card"><span class="stat-label">Resolved or closed</span><strong>${resolvedCount}</strong><span class="stat-foot">${criticalCount} critical priority</span></article></section>
    <section class="analytics-grid"><article class="form-panel analytics-panel"><div class="section-heading"><div><p class="eyebrow">LAST 7 DAYS</p><h2>New reports</h2></div></div><div class="trend-chart" role="img" aria-label="New reports by day for the last seven days">${trend}</div></article><article class="form-panel analytics-panel"><div class="section-heading"><div><p class="eyebrow">ISSUE STATUS</p><h2>Work in progress</h2></div></div><div class="status-breakdown">${statusCounts.map((row) => `<div><span class="pill status-${escapeHtml(row.className)}">${escapeHtml(row.label)}</span><strong>${row.value}</strong></div>`).join("")}</div></article><article class="form-panel analytics-panel"><div class="section-heading"><div><p class="eyebrow">TOP CATEGORIES</p><h2>What needs attention</h2></div></div>${barList(categories, maxCategory)}</article>${isOrganization ? `<article class="form-panel analytics-panel"><div class="section-heading"><div><p class="eyebrow">CAMPUS NETWORK</p><h2>Reports by campus</h2></div></div>${barList(campusCounts, maxCampus)}</article>` : ""}</section>${weeklyControls}`);
}

async function renderCampusManagement(profile) {
  const [campuses, requests] = await Promise.all([listCampuses(), listCampusRequests()]);
  const requestCards = requests.length ? `<section class="section-block"><div class="section-heading"><div><p class="eyebrow">STUDENT SUGGESTIONS</p><h2>${requests.length} pending campus ${requests.length === 1 ? "request" : "requests"}</h2></div></div><div class="issue-grid">${requests.map((request) => `<article class="issue-card"><div class="issue-card-top"><span class="pill status-open">Pending</span><span>${date(request.created_at)}</span></div><h3 class="issue-title">${escapeHtml(request.campus_name)}</h3><p class="issue-excerpt">Requested by <strong>${escapeHtml(request.student_name)}</strong></p><p class="issue-excerpt">Organization: <strong>${escapeHtml(request.organization || "Not provided")}</strong></p><button class="button button-dark button-small" type="button" data-action="approve-campus-request" data-request-id="${request.id}">Save campus to network</button></article>`).join("")}</div></section>` : `<section class="section-block"><div class="empty-state"><h3>No campus requests</h3><p>Student suggestions will appear here for review.</p></div></section>`;
  shell(profile, "/pages/org-admin/manage-campuses.html", `${pageHeading("ORGANIZATION", "Campus network", "Add a campus or update its details.")}
    <section class="form-panel campus-form"><div class="section-heading"><div><p class="eyebrow">ADD TO YOUR NETWORK</p><h2>Register a campus</h2></div></div><form class="stack-form" data-form="campus-create"><label>Campus name<input name="name" minlength="2" maxlength="100" placeholder="e.g. Bastar Campus" required></label><label>Organization<input name="organization" maxlength="150" placeholder="Organization name (optional)"></label><div class="form-actions"><button class="button button-dark" type="submit">Add campus</button></div></form></section><div class="notice notice-warning">Campus creation and updates are restricted by the API to organization administrators.</div>
    <section class="section-block"><div class="section-heading"><div><p class="eyebrow">YOUR NETWORK</p><h2>${campuses.length} ${campuses.length === 1 ? "campus" : "campuses"}</h2></div></div><div class="campus-grid">${campuses.length ? campuses.map((campus) => `<article class="campus-card"><span class="campus-symbol">⌂</span><h3>${escapeHtml(campus.name)}</h3><p>${escapeHtml(campus.organization || "No organization listed")}</p><span class="campus-status">${campus.is_active ? "Active" : "Inactive"}</span><form class="inline-update" data-form="campus-update" data-campus-id="${campus.id}"><input name="name" aria-label="Campus name" value="${escapeHtml(campus.name)}" required><input name="organization" aria-label="Organization" value="${escapeHtml(campus.organization || "")}" placeholder="Organization"><label class="user-active-toggle"><input name="is_active" type="checkbox" ${campus.is_active ? "checked" : ""}> Show in student campus choices</label><button class="button button-small" type="submit">Save changes</button></form></article>`).join("") : `<div class="empty-state"><p>No campuses registered yet.</p></div>`}</div></section>${requestCards}`);
}

async function renderUserManagement(profile) {
  const [users, campuses] = await Promise.all([listUsers(), listCampuses()]);
  const campusNames = new Map(campuses.map((campus) => [campus.id, campus.name]));
  const rows = users.length ? users.map((user) => `<article class="issue-card user-card">
    <div class="user-card-heading"><div class="user-card-badges"><span class="pill">${escapeHtml(roleNames[user.role] || nice(user.role))}</span><span class="pill ${user.is_active ? "status-resolved" : "status-closed"}">${user.is_active ? "Active" : "Inactive"}</span></div><span class="user-account-id">ID #${escapeHtml(user.id)}</span></div>
    <div class="user-identity"><span class="user-avatar" aria-hidden="true">${escapeHtml((user.name || "U").trim().slice(0, 1).toUpperCase())}</span><div><h2 class="issue-title">${escapeHtml(user.name)}</h2><p class="issue-excerpt">${escapeHtml(user.email)}</p></div></div>
    <div class="user-campus-line"><span class="user-campus-icon" aria-hidden="true">⌂</span><span><small>Campus</small><strong>${user.campus_id ? escapeHtml(campusNames.get(user.campus_id) || `Campus #${user.campus_id}`) : "No campus linked"}</strong></span></div>
    <div class="user-login-activity"><span><small>Sign-ins</small><strong>${user.login_count || 0}</strong></span><span><small>Last sign-in</small><strong>${user.last_login_at ? date(user.last_login_at) : "Never"}</strong></span></div>
    <div class="user-edit-heading"><span class="user-edit-icon" aria-hidden="true">&#9998;</span><span><strong>Account settings</strong><small>Update details and access</small></span></div>
    <form class="user-edit-form" data-form="user-update" data-user-id="${user.id}">
      <label>Name<input name="name" value="${escapeHtml(user.name)}" minlength="2" maxlength="100" required></label>
      <label>Email<input name="email" type="email" value="${escapeHtml(user.email)}" required></label>
      ${profile.role === "org_admin" ? `<label>Role<select name="role">${optionList(["student", "campus_admin", "org_admin"], user.role)}</select></label>` : ""}
      ${profile.role === "org_admin" ? `<label>Campus<select name="campus_id"><option value="">No campus</option>${campuses.filter((campus) => campus.is_active || campus.id === user.campus_id).map((campus) => `<option value="${campus.id}" ${campus.id === user.campus_id ? "selected" : ""}>${escapeHtml(campus.name)}</option>`).join("")}</select></label>` : ""}
      <label class="user-active-toggle"><input name="is_active" type="checkbox" ${user.is_active ? "checked" : ""} ${user.id === profile.id ? "disabled" : ""}> Account active</label>
      <div class="user-actions"><button class="button button-small" type="submit">Save changes</button>${user.id !== profile.id ? `<button class="button button-outline button-small" type="button" data-action="remove-user" data-user-id="${user.id}" data-user-name="${escapeHtml(user.name)}">Remove account</button>` : ""}</div>
    </form>
  </article>`).join("") : `<div class="empty-state"><h3>No campus accounts yet</h3><p>Accounts assigned to ${profile.role === "org_admin" ? "your organization" : "your campus"} will appear here.</p></div>`;
  const scope = profile.role === "org_admin" ? "organization-wide" : "your campus";
  shell(profile, "/pages/org-admin/manage-users.html", `${pageHeading(profile.role === "org_admin" ? "ORGANIZATION" : "CAMPUS ADMIN", "Campus users", `Account directory for ${scope}. Access is limited by your administrator role.`)}
    <div class="notice notice-info">Update account details and access. Removing an account turns off sign-in and keeps its reports saved.</div>
    <section class="stats-grid admin-overview-grid"><article class="stat-card"><span class="stat-label">Accounts in scope</span><strong>${users.length}</strong><span class="stat-foot">Only accounts you are allowed to manage</span></article><article class="stat-card"><span class="stat-label">Active accounts</span><strong>${users.filter((user) => user.is_active).length}</strong><span class="stat-foot">Can sign in now</span></article><article class="stat-card"><span class="stat-label">Total sign-ins</span><strong>${users.reduce((total, user) => total + (user.login_count || 0), 0)}</strong><span class="stat-foot">Across these accounts</span></article><article class="stat-card"><span class="stat-label">Campus-linked</span><strong>${users.filter((user) => user.campus_id != null).length}</strong><span class="stat-foot">Assigned to a campus</span></article></section>
    <section class="section-block"><div class="section-heading"><div><p class="eyebrow">ACCOUNT DIRECTORY</p><h2>${users.length} ${users.length === 1 ? "account" : "accounts"}</h2></div></div><div class="issue-grid">${rows}</div></section>`);
}

async function renderReportsPage(profile, isEscalation = false) {
  const title = isEscalation ? "Escalations" : "Moderation";
  const description = isEscalation
    ? "Automatically escalated issues stay here until they are resolved."
    : "Review community reports and record your decision.";
  if (isEscalation) {
    const issues = await listEscalations();
    const cards = issues.length ? issues.map((issue) => `<article class="issue-card"><div class="issue-card-top"><span class="pill status-closed">Escalated &middot; ${escapeHtml(nice(issue.status))}</span><span>${date(issue.created_at)}</span></div><h2 class="issue-title">${escapeHtml(issue.title)}</h2><p class="issue-excerpt">${escapeHtml(issue.reason)}</p><div class="admin-queue-footer"><span>Issue #${escapeHtml(issue.issue_id)} &middot; Campus #${escapeHtml(issue.campus_id ?? "Organization-wide")}</span><a class="button button-small" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.issue_id)}">Review issue</a></div></article>`).join("") : `<div class="empty-state"><span class="empty-icon">OK</span><h3>No active escalations</h3><p>Issues will appear here when they pass the response or resolution escalation threshold.</p></div>`;
    shell(profile, "/pages/org-admin/escalations.html", `${pageHeading("ORGANIZATION", title, description)}<section class="issue-grid">${cards}</section>`);
    return;
  }
  const reports = await listReports();
  const cards = reports.length ? reports.map((report) => `<article class="issue-card"><div class="issue-card-top"><span class="pill">Report #${report.id}</span><span class="pill status-open">Pending</span></div><h2 class="issue-title">${report.issue_id ? `Issue #${report.issue_id}` : `Comment #${report.comment_id}`}</h2><p class="issue-excerpt"><strong>${escapeHtml(report.reason)}</strong>${report.description ? ` &middot; ${escapeHtml(report.description)}` : ""}</p><div class="issue-meta"><span>Submitted ${date(report.created_at)}</span></div><form class="inline-update" data-form="review-report"><input type="hidden" name="report_id" value="${report.id}"><input name="reason" maxlength="1000" placeholder="Review note (optional)"><button class="button button-small" name="action" value="approve" type="submit">Keep visible</button><button class="button button-outline button-small" name="action" value="reject" type="submit">Remove item</button></form></article>`).join("") : `<div class="empty-state"><span class="empty-icon">OK</span><h3>All caught up</h3><p>There are no pending reports to review right now.</p></div>`;
  shell(profile, "/pages/org-admin/moderation.html", `${pageHeading("ORGANIZATION", title, description)}<section class="issue-grid">${cards}</section>`);
}

async function onSubmit(event) {
  const form = event.target.closest("form[data-form]");
  if (!form) return;
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form).entries());
  const submitButtons = [...form.querySelectorAll('[type="submit"]')];
  const submit = event.submitter || submitButtons[0];
  submitButtons.forEach((button) => {
    button.disabled = true;
    if (button === submit) {
      button.dataset.originalText = button.textContent;
      button.textContent = "Working...";
    }
  });
  showMessage("");
  try {
    switch (form.dataset.form) {
      case "login":
      case "admin-login": {
        await login(data.email.trim(), data.password);
        const profile = await getProfile();
        if (form.dataset.form === "admin-login" && !["campus_admin", "org_admin"].includes(profile.role)) {
          localStorage.removeItem(TOKEN_KEY);
          localStorage.removeItem(PROFILE_KEY);
          showMessage("Password accepted, but this account has the Student role. Use student sign in; only an account set up as a campus or organization admin can open this dashboard.", "error");
          break;
        }
        window.location.href = dashboardPath(profile);
        break;
      }
      case "register":
        await register(data.name.trim(), data.email.trim(), data.password);
        renderAuth("login");
        showMessage("Account created. Log in, connect your campus, then submit reports to your campus team.", "success");
        break;
      case "global-search": {
        const query = new URLSearchParams();
        if (data.search.trim()) query.set("search", data.search.trim());
        window.location.href = `${form.dataset.issuePath}${query.size ? `?${query}` : ""}`;
        break;
      }
      case "filters": {
        const query = new URLSearchParams();
        Object.entries(data).forEach(([key, value]) => { if (value) query.set(key, value); });
        window.location.search = query.toString();
        break;
      }
      case "edit-issue": {
        await updateIssue(form.dataset.issueId, { title: data.title.trim(), description: data.description.trim() });
        window.location.reload();
        break;
      }
      case "create-issue": {
        try {
          const issue = await createIssue({
            title: data.title.trim(),
            description: data.description.trim(),
            category_id: Number(data.category_id),
            is_anonymous: form.elements.is_anonymous.checked,
          });
          window.location.href = `/pages/student/issue-details.html?id=${issue.id}`;
        } catch (error) {
          const duplicate = error.data?.detail;
          if (duplicate?.code !== "duplicate_issue") throw error;
          const region = app.querySelector("[data-message]");
          if (region) region.innerHTML = `<div class="notice notice-warning">${escapeHtml(duplicate.message)} <a href="/pages/student/issue-details.html?id=${encodeURIComponent(duplicate.issue_id)}">Open report #${escapeHtml(duplicate.issue_id)} and support it</a></div>`;
        }
        break;
      }
      case "assign-campus": {
        await apiRequest("/api/users/me/campus", {
          method: "POST",
          body: { campus_id: Number(data.campus_id) },
        });
        window.location.reload();
        break;
      }
      case "campus-request":
        await requestCampus({ student_name: data.student_name.trim(), campus_name: data.campus_name.trim(), organization: data.organization?.trim() || null });
        showMessage("Campus request sent to your organization admin.", "success");
        form.reset();
        break;
      case "campus-create":
        await createCampus({ name: data.name.trim(), organization: data.organization.trim() || null });
        window.location.reload();
        break;
      case "campus-update":
        await updateCampus(form.dataset.campusId, {
          name: data.name.trim(),
          organization: data.organization.trim() || null,
          is_active: form.elements.is_active.checked,
        });
        window.location.reload();
        break;
      case "review-report":
        await reviewReport(Number(data.report_id), event.submitter?.value, data.reason.trim() || null);
        window.location.reload();
        break;
      case "weekly-report": {
        const report = await getWeeklyReport(Number(data.campus_id), data.week_start);
        const output = form.parentElement.querySelector("[data-weekly-output]");
        const metric = (label, value) => `<article class="stat-card"><span class="stat-label">${label}</span><strong>${value}</strong></article>`;
        const median = (value) => value == null ? "—" : `${Number(value).toFixed(1)} h`;
        const categories = report.top_categories?.length ? report.top_categories.map((row) => `<span class="pill">${escapeHtml(row.category)} · ${row.issues_raised}</span>`).join(" ") : "No issues raised";
        output.innerHTML = `<p class="eyebrow">WEEK OF ${escapeHtml(report.week_start)}</p><section class="stats-grid analytics-stats">${metric("Issues raised", report.issues_raised)}${metric("Issues resolved", report.issues_resolved)}${metric("Median first response", median(report.median_hours_to_first_response))}${metric("Median time to resolve", median(report.median_hours_to_resolve))}${metric("Overdue now", report.overdue_now)}${metric("Escalated now", report.escalated_now)}</section><p class="page-description"><strong>Top categories:</strong> ${categories}</p>`;
        break;
      }
      case "escalate-report":
        await escalateReport(Number(data.report_id), data.reason.trim());
        window.location.reload();
        break;
      case "comment":
        await addComment(form.dataset.issueId, data.body.trim(), form.elements.is_internal?.checked || false);
        window.location.reload();
        break;
      case "merge-issue":
        await mergeIssue(form.dataset.issueId, Number(data.target_id));
        window.location.reload();
        break;
      case "reveal-reporter": {
        const result = await revealReporter(form.dataset.issueId, data.reason.trim());
        showMessage(`Reporter: ${result.reporter_name || `account #${result.reporter_id}`}`, "success");
        form.remove();
        break;
      }
      case "report-issue":
        await reportIssue({
          issue_id: Number(form.dataset.issueId),
          reason: data.reason,
          description: data.description.trim() || null,
        });
        showMessage("Thanks. Your report has been submitted for review.", "success");
        form.reset();
        break;
      case "report-comment":
        await reportIssue({
          comment_id: Number(form.dataset.commentId),
          reason: data.reason,
          description: data.description.trim() || null,
        });
        showMessage("Thanks. Your report has been submitted for review.", "success");
        form.reset();
        break;
      case "issue-status":
        await updateIssueStatus(form.dataset.issueId, data.new_status, (data.note || "").trim());
        window.location.reload();
        break;
      case "issue-priority":
        await updateIssuePriority(form.dataset.issueId, data.priority);
        window.location.reload();
        break;
      case "user-update": {
        const changes = { name: data.name.trim(), email: data.email.trim(), is_active: form.elements.is_active.checked };
        if (form.elements.role) changes.role = data.role;
        if (form.elements.campus_id) changes.campus_id = data.campus_id.trim() ? Number(data.campus_id) : null;
        await updateUser(form.dataset.userId, changes);
        window.location.reload();
        break;
      }
      default:
        break;
    }
  } catch (error) {
    if (["login", "admin-login"].includes(form.dataset.form)) {
      const passwordInput = form.querySelector('input[name="password"]');
      const passwordToggle = form.querySelector('[data-action="toggle-password"]');
      if (passwordInput) {
        passwordInput.value = "";
        passwordInput.type = "password";
      }
      if (passwordToggle) {
        passwordToggle.textContent = "Show";
        passwordToggle.setAttribute("aria-label", "Show password");
        passwordToggle.setAttribute("aria-pressed", "false");
      }
    }
    showMessage(error.message || "Something went wrong. Please try again.");
  } finally {
    submitButtons.forEach((button) => {
      if (!button.isConnected) return;
      button.disabled = false;
      if (button === submit) button.textContent = button.dataset.originalText || "Submit";
    });
  }
}

async function onClick(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  if (button.dataset.action === "logout") logout();
  if (button.dataset.action === "retry") window.location.reload();
  if (button.dataset.action === "remove-user") {
    const name = button.dataset.userName || "this account";
    if (!window.confirm(`Remove ${name}'s access? Their reports will stay saved.`)) return;
    button.disabled = true;
    try {
      await removeUser(button.dataset.userId);
      window.location.reload();
    } catch (error) {
      showMessage(error.message || "Could not remove this account.");
      button.disabled = false;
    }
  }
  if (button.dataset.action === "approve-campus-request") {
    button.disabled = true;
    try {
      await approveCampusRequest(button.dataset.requestId);
      window.location.reload();
    } catch (error) {
      showMessage(error.message || "Could not add the requested campus.");
      button.disabled = false;
    }
  }
  if (button.dataset.action === "toggle-password") {
    const input = button.closest("label")?.querySelector('input[name="password"]');
    if (input) {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.textContent = show ? "Hide" : "Show";
      button.setAttribute("aria-label", show ? "Hide password" : "Show password");
      button.setAttribute("aria-pressed", String(show));
    }
  }
  if (button.dataset.action === "share-issue") {
    const shareData = { title: button.dataset.shareTitle || "Campus Pulse report", url: window.location.href };
    try {
      if (navigator.share) {
        await navigator.share(shareData);
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(shareData.url);
        showMessage("Report link copied to clipboard.", "success");
      } else {
        showMessage("Copy the report link from your browser address bar.", "success");
      }
    } catch (error) {
      if (error.name !== "AbortError") showMessage("Could not share this report. Try copying the address bar link.");
    }
  }
  if (button.dataset.action === "toggle-edit") {
    const panel = app.querySelector("[data-edit-panel]");
    if (panel) {
      panel.hidden = !panel.hidden;
      if (!panel.hidden) panel.querySelector("input")?.focus();
    }
  }
  if (button.dataset.action === "vote") {
    button.disabled = true;
    try {
      await voteIssue(button.dataset.issueId, button.classList.contains("button-voted"));
      const state = await getVoteStatus(button.dataset.issueId);
      button.classList.toggle("button-voted", state.has_upvoted);
      button.classList.toggle("button-outline", !state.has_upvoted);
      button.innerHTML = `${state.has_upvoted ? "&#9829; Supported" : "&#9825; Support this"} <span data-vote-count>${state.total_upvotes}</span>`;
    } catch (error) {
      showMessage(error.message);
    } finally {
      button.disabled = false;
    }
  }
}

async function init() {
  app.addEventListener("submit", onSubmit);
  app.addEventListener("click", onClick);
  app.addEventListener("change", (event) => {
    const select = event.target.closest('form[data-form="issue-status"] select[name="new_status"]');
    if (!select) return;
    const form = select.closest("form");
    const note = form.querySelector('input[name="note"]');
    if (note) {
      note.required = select.value === "resolved";
      note.minLength = note.required ? 10 : 0;
      note.placeholder = note.required ? "Resolution note (10 characters minimum)" : "Optional update note";
    }
  });
  if (page === "landing") return renderLanding();
  if (page === "login" || page === "admin-login" || page === "register") return renderAuth(page);

  if (!localStorage.getItem("campus_pulse_access_token")) {
    window.location.href = page === "admin-dashboard" ? "/admin-login/" : "/student-login/";
    return;
  }

  app.innerHTML = `<main class="workspace-loader" role="status" aria-live="polite"><div class="loader-brand"><span class="brand-mark">cp</span><strong>Campus Pulse</strong></div><p>Opening your workspace</p><div class="loader-skeleton"><i></i><i></i><i></i></div></main>`;

  try {
    const profile = await getProfile();
    const orgOnly = ["org-dashboard", "manage-campuses", "campus-analytics", "escalations", "moderation"].includes(page);
    const campusAdminPage = ["campus-dashboard", "issue-queue", "manage-issues", "campus-reports", "manage-users"].includes(page);
    const studentOnly = ["student-dashboard", "my-issues", "create-issue", "profile"].includes(page);
    if (page === "admin-dashboard") {
      window.location.href = dashboardPath(profile);
      return;
    }
    if ((orgOnly && profile.role !== "org_admin") ||
        (campusAdminPage && profile.role === "student") ||
        (page === "campus-dashboard" && profile.role === "org_admin") ||
        (studentOnly && profile.role !== "student")) {
      window.location.href = dashboardPath(profile);
      return;
    }
    switch (page) {
      case "student-dashboard": {
        const mineResult = normalizeIssueList(await listMyIssues({ page_size: 100, sort: "newest" }));
        await renderStudentDashboard(profile, mineResult);
        break;
      }
      case "all-issues": await renderIssuesPage(profile, false, false); break;
      case "my-issues": await renderIssuesPage(profile, true, false); break;
      case "create-issue": await renderCreateIssue(profile); break;
      case "issue-details": await renderIssueDetail(profile); break;
      case "profile": await renderProfile(profile); break;
      case "campus-dashboard":
      case "org-dashboard":
      case "admin-dashboard": await renderAdminDashboard(profile); break;
      case "issue-queue":
      case "manage-issues": await renderIssuesPage(profile, false, true); break;
      case "manage-campuses": await renderCampusManagement(profile); break;
      case "manage-users": await renderUserManagement(profile); break;
      case "campus-reports": await renderAnalyticsPage(profile, false); break;
      case "campus-analytics": await renderAnalyticsPage(profile, true); break;
      case "escalations": await renderReportsPage(profile, true); break;
      case "moderation": await renderReportsPage(profile); break;
      default: renderLanding();
    }
  } catch (error) {
    if (error.status === 401) {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(PROFILE_KEY);
      const adminPage = ["admin-dashboard", "org-dashboard", "campus-dashboard", "issue-queue", "manage-issues", "campus-reports", "manage-campuses", "campus-analytics", "escalations", "moderation"].includes(page);
      window.location.href = adminPage ? "/admin-login/" : "/student-login/";
      return;
    }
    app.innerHTML = `<main class="error-page"><a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><div class="error-card"><span class="unavailable-icon">!</span><p class="eyebrow">WE COULDN'T LOAD THIS PAGE</p><h1>Let's try that again.</h1><p>${escapeHtml(error.message || "An unexpected error occurred.")}</p><div class="hero-actions"><button class="button button-dark" data-action="retry">Try again</button><a class="button button-outline" href="/student-login/">Log in</a></div></div></main>`;
  }
}

init();
