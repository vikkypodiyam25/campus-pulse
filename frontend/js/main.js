import { getProfile, login, logout, register } from "./services/auth-service.js";
import { listCampuses } from "./services/campus-service.js";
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
  updateIssuePriority,
  updateIssueStatus,
  voteIssue,
} from "./services/issue-service.js";

const app = document.querySelector("#app");
const page = document.body.dataset.page || "landing";
const statuses = ["open", "acknowledged", "in_progress", "resolved", "closed", "merged"];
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
  return `<header class="topbar">
    <a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a>
    <nav class="top-links" aria-label="Main navigation">${links.map(([href, label]) => `<a href="${href}">${label}</a>`).join("")}</nav>
    <div class="top-account"><span class="avatar">${escapeHtml((profile.name || "U").slice(0, 1).toUpperCase())}</span><span class="account-name">${escapeHtml(profile.name)}</span><button class="button button-quiet button-small" data-action="logout">Log out</button></div>
  </header>`;
}

function siteSidebar(profile, active) {
  const links = profile.role === "student"
    ? [
      ["/pages/student/dashboard.html", "Overview", "⌂"],
      ["/pages/student/all-issues.html", "Explore issues", "◉"],
      ["/pages/student/my-issues.html", "My reports", "▤"],
      ["/pages/student/create-issue.html", "Report an issue", "+"],
      ["/pages/student/profile.html", "My profile", "○"],
    ]
    : profile.role === "campus_admin"
      ? [
        ["/pages/campus-admin/dashboard.html", "Overview", "⌂"],
        ["/pages/campus-admin/issue-queue.html", "Issue queue", "▤"],
        ["/pages/campus-admin/manage-issues.html", "Manage issues", "◉"],
        ["/pages/campus-admin/campus-reports.html", "Campus reports", "▥"],
      ]
      : [
        ["/pages/org-admin/dashboard.html", "Overview", "⌂"],
        ["/pages/campus-admin/manage-issues.html", "Manage issues", "◉"],
        ["/pages/org-admin/manage-campuses.html", "Campuses", "⌂"],
        ["/pages/org-admin/manage-users.html", "Users", "○"],
        ["/pages/org-admin/campus-analytics.html", "Analytics", "▥"],
        ["/pages/org-admin/escalations.html", "Escalations", "↗"],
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

function issueCard(issue, isAdmin = false) {
  const excerpt = (issue.description || "").slice(0, 150);
  return `<article class="issue-card">
    <div class="issue-card-top">${statusPill(issue.status)}${priorityPill(issue.priority)}</div>
    <a class="issue-title" href="/pages/student/issue-details.html?id=${encodeURIComponent(issue.id)}">${escapeHtml(issue.title)}</a>
    <p class="issue-excerpt">${escapeHtml(excerpt)}${issue.description?.length > 150 ? "…" : ""}</p>
    <div class="issue-meta"><span>${escapeHtml(issue.category_name || `Category ${issue.category_id}`)}</span><span>${date(issue.created_at)}</span></div>
    ${isAdmin ? `<form class="inline-update" data-form="issue-status" data-issue-id="${escapeHtml(issue.id)}"><label class="sr-only" for="status-${escapeHtml(issue.id)}">Change issue status</label><select id="status-${escapeHtml(issue.id)}" name="new_status">${optionList(statuses, issue.status)}</select><input name="note" aria-label="Update note (optional)" placeholder="Add a note"><button class="button button-small" type="submit">Update status</button></form>` : ""}
  </article>`;
}

function issueGrid(items, isAdmin = false) {
  if (!items.length) return `<div class="empty-state"><span class="empty-icon">✳</span><h3>No issues found</h3><p>Try changing your filters, or be the first to report an issue.</p><a class="button" href="/pages/student/create-issue.html">Report an issue</a></div>`;
  return `<div class="issue-grid">${items.map((issue) => issueCard(issue, isAdmin)).join("")}</div>`;
}

function renderLanding() {
  app.innerHTML = `<header class="landing-nav"><a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><div class="landing-links"><a href="/login.html">Log in</a><a class="button button-dark" href="/register.html">Join your campus <span aria-hidden="true">↗</span></a></div></header>
    <main class="landing-main"><section class="hero"><div class="hero-copy"><span class="hero-tag"><span class="tag-dot"></span> A better campus starts with a voice</span><h1>Make campus<br>better, <span>together.</span></h1><p>Spot something that needs fixing? Report it, rally your community, and see what happens next.</p><div class="hero-actions"><a class="button button-dark button-large" href="/register.html">Get started <span aria-hidden="true">↗</span></a><a class="button button-outline button-large" href="/login.html">I already have an account</a></div><div class="trust-row"><span class="trust-avatars"><i>J</i><i>A</i><i>M</i><i>+</i></span><span>Built for the people who make campus home.</span></div></div><div class="hero-art" aria-label="Campus Pulse community illustration"><div class="art-sun"></div><div class="art-orbit orbit-one"></div><div class="art-orbit orbit-two"></div><div class="art-building building-back"></div><div class="art-building building-front"><span></span><span></span><span></span><span></span><b>CP</b></div><div class="art-ground"></div><div class="art-float float-one">✓ <span>Issue resolved</span></div><div class="art-float float-two">↗ <span>12 people care</span></div><div class="art-leaf leaf-one"></div><div class="art-leaf leaf-two"></div></div></section>
    <section class="steps-section"><div class="section-intro"><p class="eyebrow">HOW IT WORKS</p><h2>From “someone should”<br>to “it’s taken care of.”</h2></div><div class="step-cards"><article><span class="step-number">01</span><div class="step-icon">✎</div><h3>Speak up</h3><p>Share what’s going on. Add details so your campus team can help.</p></article><article><span class="step-number">02</span><div class="step-icon">◎</div><h3>Build momentum</h3><p>Support issues that matter to you and keep the conversation constructive.</p></article><article><span class="step-number">03</span><div class="step-icon">↗</div><h3>See progress</h3><p>Follow updates from report to resolution. Your voice makes a difference.</p></article></div></section>
    <section class="bottom-cta"><div><p class="eyebrow">YOUR CAMPUS, YOUR COMMUNITY</p><h2>Let’s make it better.</h2><p>Good change starts with one report. Yours could be next.</p></div><a class="button button-dark button-large" href="/register.html">Create your account <span aria-hidden="true">↗</span></a></section></main>
    <footer class="landing-footer"><a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><span>Better campuses are built together.</span><span>© Campus Pulse</span></footer>`;
}

function renderAuth(kind) {
  const isLogin = kind === "login";
  app.innerHTML = `<main class="auth-page"><section class="auth-visual"><a class="brand brand-on-dark" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><div class="auth-visual-copy"><p class="eyebrow">YOUR CAMPUS, IN THE LOOP</p><h1>${isLogin ? "Welcome back<br>to your <em>community.</em>" : "Let’s make<br>campus <em>better.</em>"}</h1><p>Small actions add up. Stay connected to the issues and improvements shaping campus life.</p><div class="auth-decoration"><span>✳</span><span>●</span><span>↗</span><div></div></div></div><div class="auth-foot">A little better, every day.</div></section><section class="auth-form-wrap"><a class="auth-back" href="/">← Back to home</a><div class="auth-form-card"><p class="eyebrow">${isLogin ? "GOOD TO SEE YOU" : "GET STARTED"}</p><h2>${isLogin ? "Log in to Campus Pulse" : "Create your account"}</h2><p class="form-intro">${isLogin ? "Pick up where you left off." : "Join your campus community and make your voice count."}</p><div data-message></div><form data-form="${kind}" class="stack-form" novalidate>${isLogin ? "" : `<label>Your name<input name="name" autocomplete="name" minlength="2" maxlength="100" placeholder="e.g. Alex Morgan" required></label>`}<label>Email address<input name="email" type="email" autocomplete="email" placeholder="you@campus.edu" required></label><label>Password<input name="password" type="password" autocomplete="${isLogin ? "current-password" : "new-password"}" minlength="${isLogin ? "1" : "8"}" placeholder="${isLogin ? "Enter your password" : "At least 8 characters"}" required></label><button class="button button-dark button-full button-large" type="submit">${isLogin ? "Log in" : "Create account"} <span aria-hidden="true">↗</span></button></form><p class="auth-switch">${isLogin ? "New to Campus Pulse?" : "Already have an account?"} <a href="${isLogin ? "/register.html" : "/login.html"}">${isLogin ? "Create an account" : "Log in"}</a></p><p class="auth-privacy">By continuing, you agree to use Campus Pulse respectfully and constructively.</p></div></section></main>`;
}

function renderDashboard(profile, items, allItems = items) {
  const activeCount = items.filter((issue) => !["resolved", "closed"].includes(issue.status)).length;
  const resolvedCount = items.filter((issue) => ["resolved", "closed"].includes(issue.status)).length;
  const admin = profile.role !== "student";
  const recent = [...allItems].sort((a, b) => new Date(b.created_at) - new Date(a.created_at)).slice(0, 3);
  const action = admin
    ? `<a class="button button-dark" href="${profile.role === "campus_admin" ? "/pages/campus-admin/issue-queue.html" : "/pages/org-admin/manage-campuses.html"}">${profile.role === "campus_admin" ? "Open issue queue" : "Manage campuses"} <span>↗</span></a>`
    : `<a class="button button-dark" href="/pages/student/create-issue.html">Report an issue <span>↗</span></a>`;
  shell(profile, admin ? (profile.role === "campus_admin" ? "/pages/campus-admin/dashboard.html" : "/pages/org-admin/dashboard.html") : "/pages/student/dashboard.html",
    `${pageHeading("YOUR CAMPUS PULSE", `Hi, ${profile.name.split(" ")[0]}.`, admin ? "Here’s what’s happening across your campus community." : "Here’s what’s happening in your campus community.", action)}
    <section class="welcome-banner"><div><p class="eyebrow">ONE COMMUNITY, MANY VOICES</p><h2>${admin ? "Your campus is listening." : "Your voice belongs here."}</h2><p>${admin ? "Keep reports moving and let your community see the progress." : "Every issue shared is a chance to make campus life a little better."}</p></div><div class="banner-mark">✳</div></section>
    <section class="stats-grid"><article class="stat-card"><span class="stat-label">${admin ? "Issues to review" : "My open reports"}</span><strong>${activeCount}</strong><span class="stat-foot"><i class="stat-dot dot-orange"></i>Still in progress</span></article><article class="stat-card"><span class="stat-label">Resolved</span><strong>${resolvedCount}</strong><span class="stat-foot"><i class="stat-dot dot-green"></i>Making a difference</span></article><article class="stat-card"><span class="stat-label">${admin ? "All campus issues" : "Community reports"}</span><strong>${allItems.length}</strong><span class="stat-foot"><i class="stat-dot dot-blue"></i>Shared with the community</span></article></section>
    <section class="section-block"><div class="section-heading"><div><p class="eyebrow">FRESH FROM CAMPUS</p><h2>Recent reports</h2></div><a class="text-link" href="${admin ? "/pages/campus-admin/issue-queue.html" : "/pages/student/all-issues.html"}">See all reports <span>↗</span></a></div>${issueGrid(recent, admin)}</section>
    <section class="soft-callout"><span class="callout-icon">✳</span><div><strong>${profile.campus_id ? "Your campus community is connected." : "Your account isn’t linked to a campus yet."}</strong><p>${profile.campus_id ? "Stay kind, stay constructive, and keep the good ideas coming." : "Ask your campus administrator to link your account before submitting an issue."}</p></div></section>`);
}

async function renderIssuesPage(profile, mine, isAdmin) {
  const query = new URLSearchParams(location.search);
  const params = {
    status: query.get("status") || "",
    search: query.get("search") || "",
    sort: query.get("sort") || "newest",
    page: query.get("page") || "1",
    page_size: "20",
  };
  const result = mine ? await listMyIssues(params) : await listIssues(params);
  const active = isAdmin
    ? (profile.role === "campus_admin" ? "/pages/campus-admin/issue-queue.html" : "/pages/campus-admin/manage-issues.html")
    : mine ? "/pages/student/my-issues.html" : "/pages/student/all-issues.html";
  const title = mine ? "My reports" : isAdmin ? "Issue queue" : "Explore issues";
  shell(profile, active, `${pageHeading(mine ? "YOUR CONTRIBUTIONS" : isAdmin ? "CAMPUS WORKSPACE" : "THE COMMUNITY", title,
    mine ? "Follow the reports you’ve shared and see what’s changed." : "Browse reports, find what matters, and help move things forward.",
    isAdmin ? "" : `<a class="button button-dark" href="/pages/student/create-issue.html">+ Report an issue</a>`)}
    <form class="filter-bar" data-form="filters"><label class="search-field"><span aria-hidden="true">⌕</span><input name="search" value="${escapeHtml(params.search)}" placeholder="Search reports"></label><select name="status" aria-label="Filter by status"><option value="">All statuses</option>${optionList(statuses, params.status)}</select><select name="sort" aria-label="Sort reports">${optionList(["newest", "oldest", "priority"], params.sort)}</select><button class="button button-dark" type="submit">Apply filters</button></form>
    <div class="results-line"><span><strong>${result.total}</strong> ${result.total === 1 ? "report" : "reports"}</span><span>Page ${result.page} of ${Math.max(result.total_pages, 1)}</span></div>
    ${issueGrid(result.items, isAdmin)}
    ${result.total_pages > 1 ? `<div class="pagination">${result.page > 1 ? `<a class="button button-outline" href="?${new URLSearchParams({ ...params, page: String(result.page - 1) })}">← Previous</a>` : "<span></span>"}${result.page < result.total_pages ? `<a class="button button-outline" href="?${new URLSearchParams({ ...params, page: String(result.page + 1) })}">Next →</a>` : ""}</div>` : ""}`);
}

async function renderCreateIssue(profile) {
  const categories = await listCategories();
  shell(profile, "/pages/student/create-issue.html", `${pageHeading("SHARE WHAT NEEDS ATTENTION", "Report an issue", "A clear report helps your campus team understand what’s going on.")}
    ${profile.campus_id ? "" : `<div class="notice notice-warning">Your account is not linked to a campus yet. You can draft a report, but the API will not accept it until an administrator links your account.</div>`}
    <section class="form-panel"><form class="stack-form" data-form="create-issue"><label>Issue title<input name="title" minlength="5" maxlength="150" placeholder="A short, clear summary" required><small>5–150 characters</small></label><label>Category<select name="category_id" required><option value="">Choose a category</option>${categories.map((category) => `<option value="${escapeHtml(category.id)}">${escapeHtml(category.name)}</option>`).join("")}</select></label><label>What’s happening?<textarea name="description" rows="7" minlength="10" maxlength="5000" placeholder="Share the details that could help your campus team address this." required></textarea><small>10–5,000 characters</small></label><label class="check-row"><input type="checkbox" name="is_anonymous"><span><strong>Submit anonymously</strong><small>Your name won’t be shown on this report.</small></span></label><div class="form-actions"><a class="button button-outline" href="/pages/student/dashboard.html">Cancel</a><button class="button button-dark" type="submit">Submit report <span>↗</span></button></div></form></section>`);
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
  shell(profile, admin ? "/pages/campus-admin/issue-queue.html" : "/pages/student/all-issues.html", `<a class="back-link" href="${admin ? "/pages/campus-admin/issue-queue.html" : "/pages/student/all-issues.html"}">← Back to reports</a>
    <article class="detail-card"><div class="detail-top">${statusPill(issue.status)}${priorityPill(issue.priority)}<span class="detail-date">Reported ${date(issue.created_at)}</span></div><p class="eyebrow">${escapeHtml(issue.category_name || "CAMPUS REPORT")}</p><h1>${escapeHtml(issue.title)}</h1><p class="detail-description">${escapeHtml(issue.description)}</p><div class="detail-footer"><span>${issue.is_anonymous ? "Submitted anonymously" : "Community report"}</span><button class="button ${vote?.has_upvoted ? "button-voted" : "button-outline"}" data-action="vote" data-issue-id="${escapeHtml(issue.id)}">${vote?.has_upvoted ? "♥ Supported" : "♡ Support this"} <span data-vote-count>${vote?.total_upvotes ?? "—"}</span></button></div></article>
    ${admin ? `<section class="form-panel admin-controls"><div class="section-heading"><div><p class="eyebrow">CAMPUS TEAM</p><h2>Update this report</h2></div></div><form class="inline-update" data-form="issue-status" data-issue-id="${escapeHtml(issue.id)}"><select name="new_status" aria-label="New status">${optionList(statuses, issue.status)}</select><input name="note" placeholder="Update note (optional)"><button class="button button-dark" type="submit">Save status</button></form><form class="inline-update" data-form="issue-priority" data-issue-id="${escapeHtml(issue.id)}"><select name="priority" aria-label="Priority">${optionList(priorities, issue.priority)}</select><button class="button button-outline" type="submit">Update priority</button></form></section>` : ""}
    <div class="detail-columns"><section class="form-panel"><div class="section-heading"><div><p class="eyebrow">KEEP IT CONSTRUCTIVE</p><h2>Conversation <span class="count-badge">${comments.length}</span></h2></div></div><form class="comment-form" data-form="comment" data-issue-id="${escapeHtml(issue.id)}"><label class="sr-only" for="comment-body">Write a comment</label><textarea id="comment-body" name="body" maxlength="2000" rows="3" placeholder="Add a helpful thought or update…" required></textarea><button class="button button-dark" type="submit">Post comment</button></form><div class="comment-list">${comments.length ? comments.map((comment) => `<article class="comment-item"><div class="comment-avatar">✳</div><div><p>${escapeHtml(comment.body)}</p><small>${date(comment.created_at)}</small></div></article>`).join("") : `<p class="muted-copy">No comments yet. Be the first to add a constructive note.</p>`}</div></section>
    <aside class="detail-aside"><section class="form-panel"><p class="eyebrow">STATUS HISTORY</p><div class="timeline">${history.length ? history.map((entry) => `<div class="timeline-item"><span class="timeline-dot"></span><div><strong>${escapeHtml(nice(entry.new_status))}</strong><small>${date(entry.created_at)}</small>${entry.note ? `<p>${escapeHtml(entry.note)}</p>` : ""}</div></div>`).join("") : `<p class="muted-copy">No status updates yet.</p>`}</div></section><details class="report-panel"><summary>Report inappropriate content</summary><form class="stack-form" data-form="report-issue" data-issue-id="${escapeHtml(issue.id)}"><label>Reason<select name="reason" required><option value="">Choose a reason</option><option>Spam</option><option>Harassment</option><option>Inappropriate content</option><option>Other</option></select></label><label>Details<textarea name="description" maxlength="1000" rows="3" placeholder="Optional context"></textarea></label><button class="button button-outline" type="submit">Send report</button></form></details></aside></div>`);
}

async function renderProfile(profile) {
  let campus = null;
  if (profile.campus_id) {
    try { campus = await apiRequest(`/api/campuses/${profile.campus_id}`); } catch { campus = null; }
  }
  shell(profile, "/pages/student/profile.html", `${pageHeading("ACCOUNT", "My profile", "Your Campus Pulse account details.")}
    <section class="profile-card"><div class="profile-avatar">${escapeHtml((profile.name || "U").slice(0, 1).toUpperCase())}</div><div><p class="eyebrow">PROFILE DETAILS</p><h2>${escapeHtml(profile.name)}</h2><span class="pill">${escapeHtml(roleNames[profile.role] || nice(profile.role))}</span></div><dl class="profile-details"><div><dt>Email</dt><dd>${escapeHtml(profile.email)}</dd></div><div><dt>Campus</dt><dd>${escapeHtml(campus?.name || (profile.campus_id ? `Campus #${profile.campus_id}` : "Not linked"))}</dd></div><div><dt>Account status</dt><dd>${profile.is_active ? "Active" : "Inactive"}</dd></div></dl></section>
    ${!profile.campus_id ? `<div class="notice notice-warning">Your account is not assigned to a campus. Contact your campus administrator to get linked before submitting reports.</div>` : ""}`);
}

async function renderAdminDashboard(profile) {
  const [issues, campuses] = await Promise.all([
    listIssues({ page_size: 100 }),
    profile.role === "org_admin" ? listCampuses().catch(() => []) : Promise.resolve([]),
  ]);
  const items = issues.items || [];
  renderDashboard(profile, items, items);
  if (profile.role === "org_admin") {
    const main = app.querySelector(".main-content");
    const section = document.createElement("section");
    section.className = "section-block";
    section.innerHTML = `<div class="section-heading"><div><p class="eyebrow">ORGANIZATION</p><h2>Campus network</h2></div><a class="text-link" href="/pages/org-admin/manage-campuses.html">Manage campuses ↗</a></div><div class="campus-grid">${campuses.length ? campuses.map((campus) => `<article class="campus-card"><span class="campus-symbol">⌂</span><h3>${escapeHtml(campus.name)}</h3><p>${escapeHtml(campus.organization || "Campus community")}</p><span class="campus-status">${campus.is_active ? "Active" : "Inactive"}</span></article>`).join("") : `<div class="empty-state"><p>No campuses are available yet.</p></div>`}</div>`;
    main.append(section);
  }
}

async function renderCampusManagement(profile) {
  const campuses = await listCampuses();
  shell(profile, "/pages/org-admin/manage-campuses.html", `${pageHeading("ORGANIZATION", "Campus network", "View the campuses currently registered with your organization.")}
    <section class="section-block"><div class="section-heading"><div><p class="eyebrow">YOUR NETWORK</p><h2>${campuses.length} ${campuses.length === 1 ? "campus" : "campuses"}</h2></div></div><div class="campus-grid">${campuses.length ? campuses.map((campus) => `<article class="campus-card"><span class="campus-symbol">⌂</span><h3>${escapeHtml(campus.name)}</h3><p>${escapeHtml(campus.organization || "No organization listed")}</p><span class="campus-status">${campus.is_active ? "Active" : "Inactive"}</span></article>`).join("") : `<div class="empty-state"><p>No campuses registered yet.</p></div>`}</div></section>
    <div class="notice notice-warning">Campus listing is available. The current backend does not protect campus create/update endpoints with authentication or organization-admin permissions, so editing is intentionally unavailable in this UI. Account-to-campus assignment also needs a backend endpoint.</div>`);
}

function renderUnavailableAdmin(profile, title, eyebrow, description, capability) {
  shell(profile, location.pathname, `${pageHeading(eyebrow, title, description)}
    <section class="unavailable-card"><span class="unavailable-icon">✳</span><p class="eyebrow">BACKEND API NOT AVAILABLE</p><h2>This workspace is ready for its API.</h2><p>${escapeHtml(capability)} isn’t exposed by the current backend yet, so this page won’t show sample or misleading data.</p><div class="unavailable-next"><strong>Available today</strong><span>Issue queues, status updates, priority updates, and campus records can be managed through their live API screens.</span></div></section>`);
}

async function onSubmit(event) {
  const form = event.target.closest("form[data-form]");
  if (!form) return;
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form).entries());
  const submit = form.querySelector('[type="submit"]');
  if (submit) { submit.disabled = true; submit.dataset.originalText = submit.textContent; submit.textContent = "Working…"; }
  showMessage("");
  try {
    switch (form.dataset.form) {
      case "login":
        await login(data.email.trim(), data.password);
        window.location.href = dashboardPath(await getProfile());
        break;
      case "register":
        await register(data.name.trim(), data.email.trim(), data.password);
        renderAuth("login");
        showMessage("Account created. Log in to continue. Ask a campus administrator to link your account to a campus.", "success");
        break;
      case "filters": {
        const query = new URLSearchParams();
        Object.entries(data).forEach(([key, value]) => { if (value) query.set(key, value); });
        window.location.search = query.toString();
        break;
      }
      case "create-issue": {
        const issue = await createIssue({
          title: data.title.trim(),
          description: data.description.trim(),
          category_id: Number(data.category_id),
          is_anonymous: form.elements.is_anonymous.checked,
        });
        window.location.href = `/pages/student/issue-details.html?id=${issue.id}`;
        break;
      }
      case "comment":
        await addComment(form.dataset.issueId, data.body.trim());
        window.location.reload();
        break;
      case "report-issue":
        await reportIssue({
          issue_id: Number(form.dataset.issueId),
          reason: data.reason,
          description: data.description.trim() || null,
        });
        showMessage("Thanks. Your report has been submitted for review.", "success");
        form.reset();
        break;
      case "issue-status":
        await updateIssueStatus(form.dataset.issueId, data.new_status, data.note.trim());
        window.location.reload();
        break;
      case "issue-priority":
        await updateIssuePriority(form.dataset.issueId, data.priority);
        window.location.reload();
        break;
      default:
        break;
    }
  } catch (error) {
    showMessage(error.message || "Something went wrong. Please try again.");
  } finally {
    if (submit?.isConnected) {
      submit.disabled = false;
      submit.textContent = submit.dataset.originalText || "Submit";
    }
  }
}

async function onClick(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  if (button.dataset.action === "logout") logout();
  if (button.dataset.action === "retry") window.location.reload();
  if (button.dataset.action === "vote") {
    button.disabled = true;
    try {
      await voteIssue(button.dataset.issueId, button.classList.contains("button-voted"));
      const state = await getVoteStatus(button.dataset.issueId);
      button.classList.toggle("button-voted", state.has_upvoted);
      button.classList.toggle("button-outline", !state.has_upvoted);
      button.innerHTML = `${state.has_upvoted ? "♥ Supported" : "♡ Support this"} <span data-vote-count>${state.total_upvotes}</span>`;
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
  if (page === "landing") return renderLanding();
  if (page === "login" || page === "register") return renderAuth(page);

  if (!localStorage.getItem("campus_pulse_access_token")) {
    window.location.href = "/login.html";
    return;
  }

  try {
    const profile = await getProfile();
    const orgOnly = ["org-dashboard", "manage-campuses", "manage-users", "campus-analytics", "escalations", "moderation"].includes(page);
    const campusAdminPage = ["campus-dashboard", "issue-queue", "manage-issues", "campus-reports"].includes(page);
    const studentOnly = ["student-dashboard", "my-issues", "create-issue", "profile"].includes(page);
    if ((orgOnly && profile.role !== "org_admin") ||
        (campusAdminPage && profile.role === "student") ||
        (page === "campus-dashboard" && profile.role === "org_admin") ||
        (studentOnly && profile.role !== "student")) {
      window.location.href = dashboardPath(profile);
      return;
    }
    switch (page) {
      case "student-dashboard": {
        const mine = await listMyIssues({ page_size: 100 });
        const community = await listIssues({ page_size: 100 });
        renderDashboard(profile, mine.items, community.items);
        break;
      }
      case "all-issues": await renderIssuesPage(profile, false, false); break;
      case "my-issues": await renderIssuesPage(profile, true, false); break;
      case "create-issue": await renderCreateIssue(profile); break;
      case "issue-details": await renderIssueDetail(profile); break;
      case "profile": await renderProfile(profile); break;
      case "campus-dashboard":
      case "org-dashboard": await renderAdminDashboard(profile); break;
      case "issue-queue":
      case "manage-issues": await renderIssuesPage(profile, false, true); break;
      case "manage-campuses": await renderCampusManagement(profile); break;
      case "campus-reports": renderUnavailableAdmin(profile, "Campus reports", "CAMPUS ADMIN", "A snapshot of reports and progress for your campus.", "Report analytics and trends"); break;
      case "campus-analytics": renderUnavailableAdmin(profile, "Campus analytics", "ORGANIZATION", "Understand issue trends across your campus network.", "Cross-campus analytics"); break;
      case "manage-users": renderUnavailableAdmin(profile, "Manage users", "ORGANIZATION", "Review account access across your organization.", "User listing and role/campus assignment"); break;
      case "escalations": renderUnavailableAdmin(profile, "Escalations", "ORGANIZATION", "Keep high-priority issues moving to the right people.", "Escalation queues and actions"); break;
      case "moderation": renderUnavailableAdmin(profile, "Moderation", "ORGANIZATION", "Review community reports and keep Campus Pulse constructive.", "Moderation queues and decisions"); break;
      default: renderLanding();
    }
  } catch (error) {
    app.innerHTML = `<main class="error-page"><a class="brand" href="/"><span class="brand-mark">cp</span><span>campus<span class="brand-light">pulse</span></span></a><div class="error-card"><span class="unavailable-icon">!</span><p class="eyebrow">WE COULDN’T LOAD THIS PAGE</p><h1>Let’s try that again.</h1><p>${escapeHtml(error.message || "An unexpected error occurred.")}</p><div class="hero-actions"><button class="button button-dark" data-action="retry">Try again</button><a class="button button-outline" href="/login.html">Log in</a></div></div></main>`;
  }
}

init();