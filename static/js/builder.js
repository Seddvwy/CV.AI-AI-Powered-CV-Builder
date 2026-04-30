/* builder.js — CV Builder frontend logic */

// ── State ────────────────────────────────────────────────────────────────────

let currentCV = {};

// ── Init ─────────────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  setupChatInput();
  setupUploadZone();
  fetchCV();
});

// ── Chat ─────────────────────────────────────────────────────────────────────

function setupChatInput() {
  const input = document.getElementById("chatInput");
  if (!input) return;

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  });
}

async function sendMessage() {
  const input = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const message = input.value.trim();
  if (!message) return;

  appendMessage("user", message);
  input.value = "";
  input.style.height = "auto";
  sendBtn.disabled = true;

  const typingEl = appendTyping();

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });

    const data = await res.json();
    typingEl.remove();

    if (data.error) {
      appendMessage("ai", `⚠ Error: ${data.error}`);
    } else {
      appendMessage("ai", data.reply, data.updates_applied);
      if (data.cv) {
        currentCV = data.cv;
        updateCVPreview(data.cv);
      }
    }
  } catch (err) {
    typingEl.remove();
    appendMessage("ai", "⚠ Network error. Please try again.");
  }

  sendBtn.disabled = false;
  input.focus();
}

function appendMessage(role, text, updatesApplied = 0) {
  const messages = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = `msg msg--${role === "user" ? "user" : "ai"}`;

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";

  // Simple markdown: **bold**, line breaks
  const html = text
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>");
  bubble.innerHTML = html;

  if (updatesApplied > 0) {
    const badge = document.createElement("div");
    badge.className = "update-badge";
    badge.textContent = `✓ ${updatesApplied} field${updatesApplied > 1 ? "s" : ""} updated`;
    bubble.appendChild(badge);
  }

  div.appendChild(bubble);
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

function appendTyping() {
  const messages = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = "msg msg--ai msg-typing";
  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.innerHTML = "Thinking";
  div.appendChild(bubble);
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

async function resetChat() {
  await fetch("/api/reset-chat", { method: "POST" });
  const messages = document.getElementById("messages");
  messages.innerHTML = `
    <div class="msg msg--ai">
      <div class="msg-bubble">Chat reset. What would you like to work on?</div>
    </div>`;
}

// ── CV Data ───────────────────────────────────────────────────────────────────

async function fetchCV() {
  const res = await fetch("/api/cv");
  const cv = await res.json();
  currentCV = cv;
  updateCVPreview(cv);
  updateCounts(cv);
}

function updateCVPreview(cv) {
  updateCounts(cv);
  updateJsonView(cv);

  // Re-render the CV HTML via server
  const render = document.getElementById("cvRender");
  if (render) {
    renderCVHTML(cv, render);
  }

  // Update quick edit fields
  setField("e-name", cv.name);
  setField("e-email", cv.email);
  setField("e-phone", cv.phone);
  setField("e-location", cv.location);
  setField("e-linkedin", cv.linkedin);
  setField("e-github", cv.github);
  setField("e-summary", cv.summary);
}

function setField(id, value) {
  const el = document.getElementById(id);
  if (el) el.value = value || "";
}

function updateCounts(cv) {
  const counts = [
    ["Experience", (cv.experience || []).length],
    ["Projects", (cv.projects || []).length],
    ["Education", (cv.education || []).length],
    ["Skill Groups", Object.keys(cv.skills || {}).length],
  ];

  const rows = document.querySelectorAll(".count-row");
  rows.forEach((row, i) => {
    const badge = row.querySelector(".count-badge");
    if (badge && counts[i]) badge.textContent = counts[i][1];
  });
}

function updateJsonView(cv) {
  const el = document.getElementById("jsonSource");
  if (el) el.textContent = JSON.stringify(cv, null, 2);
}

// Client-side CV HTML renderer (mirrors cv_render.html)
function renderCVHTML(cv, container) {
  const name = esc(cv.name || "Your Name");
  const contacts = [
    cv.email && esc(cv.email),
    cv.phone && esc(cv.phone),
    cv.location && esc(cv.location),
    cv.linkedin && `<a href="https://${esc(cv.linkedin)}" target="_blank">LinkedIn</a>`,
    cv.github && `<a href="https://${esc(cv.github)}" target="_blank">GitHub</a>`,
    cv.website && `<a href="${esc(cv.website)}" target="_blank">Portfolio</a>`,
  ].filter(Boolean).join('<span style="color:#cbd5e0;padding:0 4px">·</span>');

  let html = `<div class="cv-doc">
    <div class="cv-header">
      <h1 class="cv-name">${name}</h1>
      <div class="cv-contact">${contacts}</div>
    </div>`;

  if (cv.summary) {
    html += section("Summary", `<div class="cv-section-body">${esc(cv.summary)}</div>`);
  }

  if (cv.experience?.length) {
    html += section("Experience", cv.experience.map(exp => {
      const date = [exp.start, exp.end || "Present"].filter(Boolean).join(" – ");
      return `<div class="cv-item">
        <div class="cv-item-header">
          <div><span class="cv-item-title">${esc(exp.title)}</span>
          ${exp.company ? ` <span class="cv-item-company">· ${esc(exp.company)}</span>` : ""}
          ${exp.location ? ` <span class="cv-item-location">· ${esc(exp.location)}</span>` : ""}
          </div>
          <div class="cv-item-date">${esc(date)}</div>
        </div>
        ${bulletList(exp.bullets)}
      </div>`;
    }).join(""));
  }

  if (cv.projects?.length) {
    html += section("Projects", cv.projects.map(p => {
      const nameEl = p.url
        ? `<a href="${esc(p.url)}" class="cv-item-title cv-link" target="_blank">${esc(p.name)}</a>`
        : `<span class="cv-item-title">${esc(p.name)}</span>`;
      return `<div class="cv-item">
        <div class="cv-item-header">
          <div>${nameEl}${p.tech ? ` <span class="cv-item-tech">| ${esc(p.tech)}</span>` : ""}</div>
        </div>
        ${bulletList(p.bullets)}
      </div>`;
    }).join(""));
  }

  if (cv.education?.length) {
    html += section("Education", cv.education.map(e => {
      const date = [e.start, e.end].filter(Boolean).join(" – ");
      const note = [e.gpa ? `GPA: ${e.gpa}` : "", e.notes].filter(Boolean).join(" · ");
      return `<div class="cv-item">
        <div class="cv-item-header">
          <div><span class="cv-item-title">${esc(e.degree)}</span>
          ${e.school ? ` <span class="cv-item-company">· ${esc(e.school)}</span>` : ""}
          </div>
          <div class="cv-item-date">${esc(date)}</div>
        </div>
        ${note ? `<div class="cv-edu-note">${esc(note)}</div>` : ""}
      </div>`;
    }).join(""));
  }

  if (cv.skills && Object.keys(cv.skills).length) {
    const skillsHTML = Object.entries(cv.skills).map(([cat, items]) =>
      `<div class="cv-skill-row"><span class="cv-skill-cat">${esc(cat)}:</span> <span class="cv-skill-items">${items.map(esc).join(", ")}</span></div>`
    ).join("");
    html += section("Skills", `<div class="cv-skills-grid">${skillsHTML}</div>`);
  }

  if (cv.certifications?.length) {
    html += section("Certifications", cv.certifications.map(c => {
      const right = [c.issuer, c.date].filter(Boolean).join(" – ");
      const nameEl = c.url
        ? `<a href="${esc(c.url)}" class="cv-link" target="_blank">${esc(c.name)}</a>`
        : esc(c.name);
      return `<div class="cv-item">
        <div class="cv-item-header">
          <div>${nameEl}${c.issuer ? ` <span class="cv-item-company">· ${esc(c.issuer)}</span>` : ""}</div>
          ${c.date ? `<div class="cv-item-date">${esc(c.date)}</div>` : ""}
        </div>
      </div>`;
    }).join(""));
  }

  html += "</div>";
  container.innerHTML = html;

  // Add a visual page-break indicator after ~1050px (≈ A4 page height)
  // so users can see where the second page starts
  requestAnimationFrame(() => {
    const cvDoc = container.querySelector('.cv-doc');
    if (!cvDoc || cvDoc.scrollHeight <= 1100) return;
    // Only add if not already present
    if (container.querySelector('.page-break-indicator')) return;
    const indicator = document.createElement('div');
    indicator.className = 'page-break-indicator';
    indicator.style.cssText = [
      'position:absolute',
      'left:0',
      'right:0',
      'top:1056px',
      'height:2px',
      'background:repeating-linear-gradient(90deg,#3182ce 0,#3182ce 8px,transparent 8px,transparent 16px)',
      'pointer-events:none',
      'z-index:10',
    ].join(';');
    const label = document.createElement('span');
    label.style.cssText = 'position:absolute;right:8px;top:-18px;font-size:10px;color:#3182ce;font-family:monospace;background:#eceae5;padding:1px 6px;border-radius:4px;';
    label.textContent = '— page 2 —';
    indicator.appendChild(label);
    // Insert relative to cv-render container
    const render = container.parentElement || container;
    render.style.position = 'relative';
    render.appendChild(indicator);
  });
}

function section(title, content) {
  return `<div class="cv-section">
    <div class="cv-section-title">${title}</div>
    ${content}
  </div>`;
}

function bulletList(bullets) {
  if (!bullets?.length) return "";
  return `<ul class="cv-bullets">${bullets.map(b => `<li>${esc(b)}</li>`).join("")}</ul>`;
}

function esc(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ── Quick Edit ────────────────────────────────────────────────────────────────

async function saveEdits() {
  const updates = {
    name: document.getElementById("e-name").value,
    email: document.getElementById("e-email").value,
    phone: document.getElementById("e-phone").value,
    location: document.getElementById("e-location").value,
    linkedin: document.getElementById("e-linkedin").value,
    github: document.getElementById("e-github").value,
    summary: document.getElementById("e-summary").value,
  };

  const res = await fetch("/api/cv", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(updates),
  });

  const data = await res.json();
  if (data.cv) {
    currentCV = data.cv;
    updateCVPreview(data.cv);
    showCompileStatus("✓ Saved", "success");
  }
}

// ── PDF Compilation ───────────────────────────────────────────────────────────

async function compilePDF() {
  const btn = document.getElementById("compileBtn");
  const fullBtn = document.querySelector(".compile-btn-full");
  const template = document.getElementById("templateSelect")?.value || "modern";

  [btn, fullBtn].forEach(b => { if (b) { b.disabled = true; b.textContent = "Compiling..."; } });
  showCompileStatus("Compiling LaTeX... this may take a few seconds", "");

  try {
    const res = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ template }),
    });

    const data = await res.json();

    if (data.ok) {
      showCompileStatus(`✓ PDF ready — downloading`, "success");
      // Trigger download
      const a = document.createElement("a");
      a.href = data.download_url;
      a.download = data.filename;
      a.click();
    } else {
      showCompileStatus(`✗ ${data.error}`, "error");
    }
  } catch (err) {
    showCompileStatus("✗ Network error", "error");
  }

  [btn, fullBtn].forEach(b => {
    if (b) {
      b.disabled = false;
      b.innerHTML = b === btn ? '<span class="compile-icon">⬇</span> Download PDF' : "⬇ Compile & Download PDF";
    }
  });
}

function showCompileStatus(message, type) {
  const el = document.getElementById("compileStatus");
  if (!el) return;
  el.textContent = message;
  el.className = "compile-status" + (type ? ` ${type}` : "");
  el.style.display = message ? "block" : "none";
}

// ── LaTeX & Tabs ─────────────────────────────────────────────────────────────

function switchTab(name) {
  document.querySelectorAll(".tab-content").forEach(el => el.style.display = "none");
  document.querySelectorAll(".tab-btn").forEach(el => el.classList.remove("tab-active"));

  const content = document.getElementById(`tab-${name}`);
  if (content) { content.style.display = name === "rendered" ? "flex" : "block"; }

  const buttons = document.querySelectorAll(".tab-btn");
  const tabNames = ["rendered", "latex", "json"];
  const idx = tabNames.indexOf(name);
  if (buttons[idx]) buttons[idx].classList.add("tab-active");

  if (name === "latex") refreshLatex();
}

async function refreshLatex() {
  const el = document.getElementById("latexSource");
  if (!el) return;
  el.textContent = "Loading...";
  try {
    const template = document.getElementById("templateSelect")?.value || "modern";
    const res = await fetch(`/api/latex-preview?template=${encodeURIComponent(template)}`);
    const data = await res.json();
    el.textContent = data.latex || "No content yet.";
  } catch {
    el.textContent = "Error loading LaTeX source.";
  }
}

async function copyLatex() {
  const el = document.getElementById("latexSource");
  if (el) {
    await navigator.clipboard.writeText(el.textContent);
    showCompileStatus("✓ LaTeX copied to clipboard", "success");
    setTimeout(() => showCompileStatus("", ""), 2000);
  }
}

// ── Upload Zone ───────────────────────────────────────────────────────────────

function setupUploadZone() {
  const zone = document.getElementById("uploadZone");
  const fileInput = document.getElementById("latexUpload");
  if (!zone || !fileInput) return;

  zone.addEventListener("click", () => fileInput.click());

  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("drag-over");
  });

  zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));

  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("drag-over");
    const file = e.dataTransfer.files[0];
    if (file) uploadLatex(file);
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files[0]) uploadLatex(fileInput.files[0]);
  });
}

async function uploadLatex(file) {
  const status = document.getElementById("uploadStatus");
  status.textContent = "Parsing CV with AI...";

  const form = new FormData();
  form.append("file", file);

  try {
    const res = await fetch("/api/upload-latex", { method: "POST", body: form });
    const data = await res.json();

    if (data.ok) {
      status.textContent = "✓ " + data.message;
      currentCV = data.cv;
      updateCVPreview(data.cv);
      appendMessage("ai", data.message + "\n\nWhat would you like to update or add?");
    } else {
      status.textContent = "✗ " + data.error;
    }
  } catch (err) {
    status.textContent = "✗ Upload failed";
  }
}
