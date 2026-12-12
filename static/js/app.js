/**
 * app.js – NITHU AI frontend logic
 *
 * Responsibilities:
 *   • Sidebar: load conversations, new chat, rename, delete, search, settings
 *   • Chat area: display messages, typing indicator, auto-scroll
 *   • Input: send on Enter/button, auto-resize textarea, char counter
 *   • Message rendering: safe markdown → HTML via simple parser
 *   • Actions: copy, regenerate
 *   • Persistence: all state lives in the Flask/SQLite backend
 */

"use strict";

/* ══════════════════════════════════════════════════════════
   Constants
   ══════════════════════════════════════════════════════════ */
const MAX_CHARS = 8000;

// Image generation patterns (aligned with backend free_image_service.py)
const IMAGE_PATTERNS = [
  /^(?:generate|create|make)\s+(?:an?\s+)?(?:image|picture|photo|drawing|art|illustration|wallpaper|logo|portrait)\b/i,
  /^draw\s+/i,
  /^(?:show\s+me\s+)?(?:an?\s+)?(?:image|picture|photo)\s+of\s+/i,
  /(?:image|padam|படம்)\s+generate\s+(?:pannu|பண்ணு)/i,
  /(?:image|padam|படம்)\s+(?:varai|வரை)/i,
];

/* ══════════════════════════════════════════════════════════
   State
   ══════════════════════════════════════════════════════════ */
let currentConvId   = null;   // active conversation id (integer or null)
let isBusy          = false;  // waiting for AI reply
let lastUserMessage = null;   // for Regenerate
let allConversations = [];    // cached list from server

/* ══════════════════════════════════════════════════════════
   DOM refs
   ══════════════════════════════════════════════════════════ */
const chatArea       = document.getElementById("chatArea");
const messageInput   = document.getElementById("messageInput");
const sendBtn        = document.getElementById("sendBtn");
const convList       = document.getElementById("convList");
const searchInput    = document.getElementById("searchInput");
const charCounter    = document.getElementById("charCounter");
const headerConvName = document.getElementById("headerConvName");

/* Image options */
const imageOptions     = document.getElementById("imageOptions");
const styleSelect      = document.getElementById("styleSelect");
const aspectRatioSelect = document.getElementById("aspectRatioSelect");

/* Modals */
const renameModal    = document.getElementById("renameModal");
const confirmModal   = document.getElementById("confirmModal");
const settingsModal  = document.getElementById("settingsModal");

/* Toast container */
const toastContainer = document.getElementById("toastContainer");

/* ══════════════════════════════════════════════════════════
   Safe Markdown renderer
   Renders ONLY safe HTML from AI output – no raw innerHTML
   from user content.
   ══════════════════════════════════════════════════════════ */
function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderMarkdown(text) {
  // Extract code blocks first (replace with placeholders)
  const codeBlocks = [];
  text = text.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
    const idx = codeBlocks.length;
    codeBlocks.push({ lang: lang || "text", code: code.trimEnd() });
    return `\x00CODE${idx}\x00`;
  });

  // Inline code (protect with placeholders before HTML escaping)
  const inlineCodeBlocks = [];
  text = text.replace(/`([^`\n]+)`/g, (_, code) => {
    const idx = inlineCodeBlocks.length;
    inlineCodeBlocks.push(escapeHtml(code));
    return `\x00ICODE${idx}\x00`;
  });

  // Escape HTML in remaining text (not in code)
  const parts = text.split(/(\x00(?:CODE|ICODE)\d+\x00)/);
  text = parts.map(p =>
    /^\x00(?:CODE|ICODE)\d+\x00$/.test(p) ? p : escapeHtml(p)
  ).join("");

  // Bold and italic (after escaping)
  text = text.replace(/\*\*\*(.+?)\*\*\*/g, "<strong><em>$1</em></strong>");
  text = text.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/\*(.+?)\*/g, "<em>$1</em>");
  text = text.replace(/__(.+?)__/g, "<strong>$1</strong>");
  text = text.replace(/_(.+?)_/g, "<em>$1</em>");

  // Headings
  text = text.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  text = text.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  text = text.replace(/^# (.+)$/gm, "<h1>$1</h1>");

  // Blockquote
  text = text.replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");

  // Unordered list
  text = text.replace(/((?:^- .+\n?)+)/gm, match => {
    const items = match.trim().split("\n").map(l =>
      `<li>${l.replace(/^- /, "")}</li>`
    ).join("");
    return `<ul>${items}</ul>`;
  });

  // Ordered list
  text = text.replace(/((?:^\d+\. .+\n?)+)/gm, match => {
    const items = match.trim().split("\n").map(l =>
      `<li>${l.replace(/^\d+\. /, "")}</li>`
    ).join("");
    return `<ol>${items}</ol>`;
  });

  // Markdown images: ![alt](url) — supports /static/... and https://...
  const imageBlocks = [];
  text = text.replace(/!\[([^\]]*)\]\(((?:https?:\/\/|\/static\/)[^\s\)]+)\)/g, (_, alt, url) => {
    const idx = imageBlocks.length;
    imageBlocks.push({ alt: alt || "Generated image", url });
    return `\x00IMG${idx}\x00`;
  });

  // Links
  text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s\)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
  );

  // Paragraphs: split by double newline
  const lines = text.split(/\n\n+/);
  text = lines.map(block => {
    block = block.trim();
    if (!block) return "";
    if (/^<(h[1-3]|ul|ol|blockquote|pre)/.test(block)) return block;
    if (/^\x00(CODE|IMG)\d+\x00$/.test(block)) return block;
    return `<p>${block.replace(/\n/g, "<br>")}</p>`;
  }).join("\n");

  // Restore image blocks
  text = text.replace(/\x00IMG(\d+)\x00/g, (_, i) => {
    const { alt, url } = imageBlocks[parseInt(i, 10)];
    const safeUrl = url; // already escapeHtml-processed
    return `
<div class="image-container">
  <img src="${safeUrl}" alt="${alt}" loading="lazy">
  <div class="image-overlay">
    <a href="${safeUrl}" target="_blank" rel="noopener noreferrer" class="image-btn" title="Open in new tab">Open</a>
    <a href="${safeUrl}" download="nithu-ai-image.png" class="image-btn" title="Download image">Download</a>
  </div>
</div>`;
  });

  // Restore inline code blocks
  text = text.replace(/\x00ICODE(\d+)\x00/g, (_, i) =>
    `<code>${inlineCodeBlocks[parseInt(i, 10)]}</code>`
  );

  // Restore code blocks
  text = text.replace(/\x00CODE(\d+)\x00/g, (_, i) => {
    const { lang, code } = codeBlocks[parseInt(i, 10)];
    const id = "cb-" + Math.random().toString(36).slice(2, 8);
    return `
<div class="code-block">
  <div class="code-header">
    <span>${escapeHtml(lang)}</span>
    <button class="code-copy-btn" onclick="copyCode('${id}')">Copy</button>
  </div>
  <pre><code id="${id}">${escapeHtml(code)}</code></pre>
</div>`;
  });

  return text;
}

/* ══════════════════════════════════════════════════════════
   Toast notifications
   ══════════════════════════════════════════════════════════ */
function showToast(message, type = "info", duration = 3000) {
  const icons = { success: "✓", error: "✕", info: "ℹ" };
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type] || "ℹ"}</span><span>${escapeHtml(message)}</span>`;
  toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.style.animation = "none";
    toast.style.opacity = "0";
    toast.style.transform = "translateX(20px)";
    toast.style.transition = "all 0.25s ease";
    setTimeout(() => toast.remove(), 260);
  }, duration);
}

/* ══════════════════════════════════════════════════════════
   API helpers
   ══════════════════════════════════════════════════════════ */
async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

/* ══════════════════════════════════════════════════════════
   Sidebar – conversation list
   ══════════════════════════════════════════════════════════ */
async function loadConversations() {
  const { ok, data } = await apiFetch("/api/conversations");
  if (!ok) return;
  allConversations = data.conversations || [];
  renderConversations(allConversations);
}

function renderConversations(list) {
  if (!list.length) {
    convList.innerHTML = `<div class="conv-empty">No conversations yet.<br>Start a new chat!</div>`;
    return;
  }

  convList.innerHTML = "";
  list.forEach(conv => {
    const item = document.createElement("div");
    item.className = "conv-item" + (conv.id === currentConvId ? " active" : "");
    item.dataset.id = conv.id;

    // Safe text
    const title = document.createTextNode(conv.title || "New Chat");
    const titleSpan = document.createElement("span");
    titleSpan.className = "conv-title";
    titleSpan.appendChild(title);

    item.innerHTML = `<span class="conv-icon">💬</span>`;
    item.appendChild(titleSpan);

    const actions = document.createElement("div");
    actions.className = "conv-actions";
    actions.innerHTML = `
      <button class="conv-btn rename-btn" title="Rename">✏️</button>
      <button class="conv-btn del" title="Delete">🗑️</button>
    `;

    actions.querySelector(".rename-btn").addEventListener("click", e => {
      e.stopPropagation();
      openRenameModal(conv.id, conv.title);
    });

    actions.querySelector(".del").addEventListener("click", e => {
      e.stopPropagation();
      openConfirmModal(
        "Delete Conversation",
        `Delete "${conv.title}"? This cannot be undone.`,
        async () => {
          const r = await apiFetch(`/api/conversations/${conv.id}`, { method: "DELETE" });
          if (r.ok) {
            showToast("Conversation deleted.", "success");
            if (currentConvId === conv.id) startNewChat();
            else loadConversations();
          } else {
            showToast("Could not delete conversation.", "error");
          }
        },
        "danger"
      );
    });

    item.appendChild(actions);

    item.addEventListener("click", () => loadConversation(conv.id));
    convList.appendChild(item);
  });
}

/* Filter on search input */
searchInput.addEventListener("input", () => {
  const q = searchInput.value.trim().toLowerCase();
  if (!q) {
    renderConversations(allConversations);
    return;
  }
  renderConversations(allConversations.filter(c =>
    (c.title || "").toLowerCase().includes(q)
  ));
});

/* ══════════════════════════════════════════════════════════
   Load a conversation into the chat area
   ══════════════════════════════════════════════════════════ */
async function loadConversation(convId) {
  const { ok, data } = await apiFetch(`/api/conversations/${convId}`);
  if (!ok) {
    showToast("Could not load conversation.", "error");
    return;
  }

  currentConvId = convId;
  chatArea.innerHTML = "";

  const wrapper = document.createElement("div");
  wrapper.className = "messages-wrapper";
  chatArea.appendChild(wrapper);

  const messages = data.messages || [];
  if (!messages.length) {
    showWelcomeScreen();
  } else {
    messages.forEach(m => appendMessage(m.role, m.content, m.created_at, wrapper));
  }

  updateHeaderTitle(data.conversation?.title || "Chat");
  loadConversations(); // refresh sidebar highlight

  scrollToBottom(true);
  closeMobileSidebar();
}

/* ══════════════════════════════════════════════════════════
   Welcome screen
   ══════════════════════════════════════════════════════════ */
function showWelcomeScreen() {
  chatArea.innerHTML = `
    <div class="welcome-screen" id="welcomeScreen">
      <div class="welcome-logo">N</div>
      <h1 class="welcome-title">Hello, I'm NITHU AI</h1>
      <p class="welcome-sub">Your Personal AI Assistant</p>
      <div class="suggestions">
        <div class="suggest-card" onclick="useSuggestion(this)">
          <span class="suggest-emoji">💡</span>
          <span class="suggest-text">Explain anything clearly</span>
        </div>
        <div class="suggest-card" onclick="useSuggestion(this)">
          <span class="suggest-emoji">💻</span>
          <span class="suggest-text">Write code and debug</span>
        </div>
        <div class="suggest-card" onclick="useSuggestion(this)">
          <span class="suggest-emoji">🎨</span>
          <span class="suggest-text">Generate image of a cute cat</span>
        </div>
        <div class="suggest-card" onclick="useSuggestion(this)">
          <span class="suggest-emoji">📚</span>
          <span class="suggest-text">Help me learn anything</span>
        </div>
      </div>
    </div>
  `;
}

function useSuggestion(card) {
  const text = card.querySelector(".suggest-text").textContent;
  messageInput.value = text;
  autoResizeInput();
  updateCharCounter();
  messageInput.focus();
}

/* ══════════════════════════════════════════════════════════
   Start a fresh chat
   ══════════════════════════════════════════════════════════ */
function startNewChat() {
  currentConvId = null;
  lastUserMessage = null;
  chatArea.innerHTML = "";
  showWelcomeScreen();
  updateHeaderTitle("NITHU AI");
  loadConversations();
  messageInput.value = "";
  autoResizeInput();
  updateCharCounter();
  messageInput.focus();
  closeMobileSidebar();
}

/* ══════════════════════════════════════════════════════════
   Append a message bubble to the wrapper
   ══════════════════════════════════════════════════════════ */
function getOrCreateWrapper() {
  let wrapper = chatArea.querySelector(".messages-wrapper");
  if (!wrapper) {
    chatArea.innerHTML = "";
    wrapper = document.createElement("div");
    wrapper.className = "messages-wrapper";
    chatArea.appendChild(wrapper);
  }
  return wrapper;
}

function appendMessage(role, content, timestamp, wrapper) {
  if (!wrapper) wrapper = getOrCreateWrapper();

  const isUser = role === "user";
  const timeStr = timestamp
    ? formatTime(timestamp)
    : formatTime(new Date().toISOString());

  const row = document.createElement("div");
  row.className = "message-row " + (isUser ? "user" : "bot");
  row.dataset.role = role;
  row.dataset.content = content; // store raw for copy/regenerate

  if (!isUser) {
    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = "N";
    avatar.style.background = "var(--text-primary)";
    avatar.style.color = "var(--bg-main)";
    row.appendChild(avatar);
  }

  const body = document.createElement("div");
  body.className = "msg-body";

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";

  if (isUser) {
    // User messages: plain text, safe
    bubble.textContent = content;
  } else {
    // Bot messages: render markdown (safe implementation)
    bubble.innerHTML = renderMarkdown(content);
  }

  body.appendChild(bubble);

  // Meta row
  const meta = document.createElement("div");
  meta.className = "msg-meta";

  const timeEl = document.createElement("span");
  timeEl.className = "msg-time";
  timeEl.textContent = timeStr;
  meta.appendChild(timeEl);

  if (!isUser) {
    const actions = document.createElement("div");
    actions.className = "msg-actions";
    actions.innerHTML = `
      <button class="msg-action-btn" title="Copy response" onclick="copyBubble(this)">📋 Copy</button>
      <button class="msg-action-btn" title="Regenerate" onclick="regenerateResponse(this)">🔄 Regen</button>
    `;
    meta.appendChild(actions);
  }

  body.appendChild(meta);

  if (isUser) {
    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = "U";
    avatar.style.background = "var(--bg-input)";
    avatar.style.color = "var(--text-primary)";
    row.appendChild(body);
    row.appendChild(avatar);
  } else {
    row.appendChild(body);
  }

  wrapper.appendChild(row);
  return row;
}

/* ══════════════════════════════════════════════════════════
   Append image message
   ══════════════════════════════════════════════════════════ */
function appendImageMessage(content, imageUrl, wrapper) {
  if (!wrapper) wrapper = getOrCreateWrapper();

  const timeStr = formatTime(new Date().toISOString());

  const row = document.createElement("div");
  row.className = "message-row bot";
  row.dataset.role = "assistant";
  row.dataset.content = content;

  const avatar = document.createElement("div");
  avatar.className = "msg-avatar";
  avatar.textContent = "N";
  avatar.style.background = "var(--text-primary)";
  avatar.style.color = "var(--bg-main)";
  row.appendChild(avatar);

  const body = document.createElement("div");
  body.className = "msg-body";

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";

  // Extract just the description text (remove markdown image syntax)
  const descMatch = content.match(/\*\*(.+?)\*\*/);
  const description = escapeHtml(descMatch ? descMatch[1] : "Generated image");
  const safeUrl = escapeHtml(imageUrl);

  // Create image container with overlay
  bubble.innerHTML = `
    <div class="image-container">
      <img src="${safeUrl}" alt="${description}" loading="lazy">
      <div class="image-overlay">
        <a href="${safeUrl}" target="_blank" rel="noopener noreferrer" class="image-btn" title="Open in new tab">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
            <polyline points="15 3 21 3 21 9"></polyline>
            <line x1="10" y1="14" x2="21" y2="3"></line>
          </svg>
          Open
        </a>
        <a href="${safeUrl}" download="nithu-ai-image.png" class="image-btn" title="Download image">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
            <polyline points="7 10 12 15 17 10"></polyline>
            <line x1="12" y1="15" x2="12" y2="3"></line>
          </svg>
          Download
        </a>
      </div>
    </div>
  `;

  body.appendChild(bubble);

  // Meta row
  const meta = document.createElement("div");
  meta.className = "msg-meta";

  const timeEl = document.createElement("span");
  timeEl.className = "msg-time";
  timeEl.textContent = timeStr;
  meta.appendChild(timeEl);

  const actions = document.createElement("div");
  actions.className = "msg-actions";
  const copyUrlBtn = document.createElement("button");
  copyUrlBtn.className = "msg-action-btn";
  copyUrlBtn.title = "Copy image URL";
  copyUrlBtn.textContent = "📋 Copy URL";
  copyUrlBtn.addEventListener("click", () => copyImageUrl(imageUrl));
  actions.appendChild(copyUrlBtn);
  meta.appendChild(actions);

  body.appendChild(meta);
  row.appendChild(body);

  wrapper.appendChild(row);
  return row;
}

function copyImageUrl(url) {
  copyToClipboard(url);
  showToast("Image URL copied!", "success", 1800);
}

/* ══════════════════════════════════════════════════════════
   Typing indicator
   ══════════════════════════════════════════════════════════ */
function showTyping() {
  const wrapper = getOrCreateWrapper();
  const row = document.createElement("div");
  row.className = "typing-row";
  row.id = "typingRow";

  const avatar = document.createElement("div");
  avatar.className = "msg-avatar";
  avatar.textContent = "N";
  avatar.style.background = "var(--text-primary)";
  avatar.style.color = "var(--bg-main)";

  const bubble = document.createElement("div");
  bubble.className = "typing-bubble";
  bubble.innerHTML = `
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
  `;

  row.appendChild(avatar);
  row.appendChild(bubble);
  wrapper.appendChild(row);
  scrollToBottom();
  return row;
}

function hideTyping() {
  document.getElementById("typingRow")?.remove();
}

/* ══════════════════════════════════════════════════════════
   Send message
   ══════════════════════════════════════════════════════════ */
async function sendMessage() {
  const text = messageInput.value.trim();
  if (!text || isBusy) return;
  if (text.length > MAX_CHARS) {
    showToast(`Message too long (max ${MAX_CHARS} characters).`, "error");
    return;
  }

  // Clear welcome screen
  document.getElementById("welcomeScreen")?.remove();

  // Check if this is an image command and get options
  const isImageCommand = detectImageCommand(text);
  const style = isImageCommand ? styleSelect.value : null;
  const aspectRatio = isImageCommand ? aspectRatioSelect.value : null;

  messageInput.value = "";
  autoResizeInput();
  updateCharCounter();
  updateImageOptionsVisibility(); // Hide options panel

  lastUserMessage = text;
  isBusy = true;
  sendBtn.disabled = true;

  const wrapper = getOrCreateWrapper();

  // Add visual indicator for image requests
  if (isImageCommand) {
    const userRow = appendMessage("user", text, null, wrapper);
    userRow.classList.add('has-image-request');
  } else {
    appendMessage("user", text, null, wrapper);
  }

  scrollToBottom();
  showTyping();

  try {
    const payload = {
      message: text,
      conversation_id: currentConvId,
    };
    if (isImageCommand) {
      payload.style = style;
      payload.aspect_ratio = aspectRatio;
    }

    const { ok, data } = await apiFetch("/api/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    hideTyping();

    if (!ok) {
      showErrorBubble(data.error || "Something went wrong. Please try again.", wrapper);
      return;
    }

    // Set active conversation from response
    if (data.conversation_id && !currentConvId) {
      currentConvId = data.conversation_id;
    }

    // Check if response contains an image
    if (data.is_image && data.image_url) {
      // Handle image response
      appendImageMessage(data.reply || "Generated image", data.image_url, wrapper);
    } else {
      // Regular text response
      appendMessage("assistant", data.reply || "(no response)", null, wrapper);
    }

    scrollToBottom();
    loadConversations(); // refresh sidebar

  } catch (err) {
    hideTyping();
    showErrorBubble("Network error. Please check your connection.", wrapper);
  } finally {
    isBusy = false;
    sendBtn.disabled = false;
    messageInput.focus();
  }
}

function showErrorBubble(message, wrapper) {
  if (!wrapper) wrapper = getOrCreateWrapper();
  const row = document.createElement("div");
  row.className = "message-row bot";

  const avatar = document.createElement("div");
  avatar.className = "msg-avatar";
  avatar.textContent = "⚠️";

  const body = document.createElement("div");
  body.className = "msg-body";

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.style.borderColor = "rgba(248,113,113,0.4)";
  bubble.style.color = "#fca5a5";
  bubble.textContent = message;

  body.appendChild(bubble);
  row.appendChild(avatar);
  row.appendChild(body);
  wrapper.appendChild(row);
  scrollToBottom();
}

/* ══════════════════════════════════════════════════════════
   Regenerate last response
   ══════════════════════════════════════════════════════════ */
async function regenerateResponse(btn) {
  if (isBusy) return;

  // Find the last bot message row and remove it, then resend
  const wrapper = getOrCreateWrapper();
  const rows = wrapper.querySelectorAll(".message-row");

  // We will resend the last user message
  const userRows = [...rows].filter(r => r.dataset.role === "user");
  if (!userRows.length) return;

  const lastUserRow = userRows[userRows.length - 1];
  const msgText = lastUserRow.dataset.content;
  if (!msgText) return;

  // Remove all messages after the last user message
  let found = false;
  [...rows].forEach(r => {
    if (r === lastUserRow) { found = true; return; }
    if (found) r.remove();
  });

  isBusy = true;
  sendBtn.disabled = true;
  showTyping();

  try {
    const isImageCommand = detectImageCommand(msgText);
    const payload = {
      message: msgText,
      conversation_id: currentConvId,
      regenerate: true,
    };
    if (isImageCommand) {
      payload.style = styleSelect.value;
      payload.aspect_ratio = aspectRatioSelect.value;
    }

    const { ok, data } = await apiFetch("/api/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    hideTyping();

    if (!ok) {
      showErrorBubble(data.error || "Regeneration failed.", wrapper);
      return;
    }

    if (data.is_image && data.image_url) {
      appendImageMessage(data.reply || "Generated image", data.image_url, wrapper);
    } else {
      appendMessage("assistant", data.reply || "(no response)", null, wrapper);
    }
    scrollToBottom();

  } catch {
    hideTyping();
    showErrorBubble("Network error during regeneration.", wrapper);
  } finally {
    isBusy = false;
    sendBtn.disabled = false;
  }
}

/* ══════════════════════════════════════════════════════════
   Copy helpers
   ══════════════════════════════════════════════════════════ */
function copyBubble(btn) {
  const bubble = btn.closest(".msg-body").querySelector(".msg-bubble");
  const text = bubble.innerText || bubble.textContent;
  copyToClipboard(text, btn, "📋 Copy");
}

function copyCode(id) {
  const el = document.getElementById(id);
  if (!el) return;
  copyToClipboard(el.textContent);
  showToast("Code copied!", "success", 1800);
}

function copyToClipboard(text, btn, resetLabel) {
  navigator.clipboard.writeText(text).then(() => {
    if (btn) {
      const orig = btn.textContent;
      btn.textContent = "✓ Copied";
      setTimeout(() => { btn.textContent = resetLabel || orig; }, 1800);
    }
    if (!btn) showToast("Copied to clipboard!", "success", 1800);
  }).catch(() => {
    showToast("Could not copy to clipboard.", "error");
  });
}

/* ══════════════════════════════════════════════════════════
   Input helpers
   ══════════════════════════════════════════════════════════ */
function autoResizeInput() {
  messageInput.style.height = "auto";
  messageInput.style.height = Math.min(messageInput.scrollHeight, 160) + "px";
}

function updateCharCounter() {
  const len = messageInput.value.length;
  charCounter.textContent = `${len} / ${MAX_CHARS}`;
  charCounter.className = "char-counter";
  if (len > MAX_CHARS * 0.9) charCounter.classList.add("limit");
  else if (len > MAX_CHARS * 0.75) charCounter.classList.add("warn");
}

/* ══════════════════════════════════════════════════════════
   Input handlers
   ══════════════════════════════════════════════════════════ */
messageInput.addEventListener("input", () => {
  autoResizeInput();
  updateCharCounter();
  updateImageOptionsVisibility();
});

messageInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

/* ══════════════════════════════════════════════════════════
   Scroll
   ══════════════════════════════════════════════════════════ */
function scrollToBottom(instant = false) {
  if (instant) {
    chatArea.scrollTop = chatArea.scrollHeight;
  } else {
    requestAnimationFrame(() => {
      chatArea.scrollTo({ top: chatArea.scrollHeight, behavior: "smooth" });
    });
  }
}

/* ══════════════════════════════════════════════════════════
   Header title
   ══════════════════════════════════════════════════════════ */
function updateHeaderTitle(title) {
  if (headerConvName) headerConvName.textContent = title;
}

/* ══════════════════════════════════════════════════════════
   Time formatter
   ══════════════════════════════════════════════════════════ */
function formatTime(isoString) {
  try {
    const d = new Date(isoString);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

/* ══════════════════════════════════════════════════════════
   Rename modal
   ══════════════════════════════════════════════════════════ */
let _renameTarget = null;

function openRenameModal(convId, currentTitle) {
  _renameTarget = convId;
  document.getElementById("renameInput").value = currentTitle || "";
  renameModal.classList.remove("hidden");
  document.getElementById("renameInput").focus();
}

function closeRenameModal() {
  renameModal.classList.add("hidden");
  _renameTarget = null;
}

async function confirmRename() {
  const newTitle = document.getElementById("renameInput").value.trim();
  if (!newTitle || !_renameTarget) return;

  const { ok, data } = await apiFetch(`/api/conversations/${_renameTarget}`, {
    method: "PATCH",
    body: JSON.stringify({ title: newTitle }),
  });

  closeRenameModal();

  if (ok) {
    showToast("Conversation renamed.", "success");
    loadConversations();
    if (_renameTarget === currentConvId) updateHeaderTitle(newTitle);
  } else {
    showToast(data.error || "Could not rename.", "error");
  }
}

document.getElementById("renameInput")?.addEventListener("keydown", e => {
  if (e.key === "Enter") confirmRename();
  if (e.key === "Escape") closeRenameModal();
});

/* ══════════════════════════════════════════════════════════
   Confirm modal (generic)
   ══════════════════════════════════════════════════════════ */
let _confirmCallback = null;

function openConfirmModal(title, description, onConfirm, style = "confirm") {
  document.getElementById("confirmTitle").textContent   = title;
  document.getElementById("confirmDesc").textContent    = description;
  const btn = document.getElementById("confirmOkBtn");
  btn.className = "btn-modal " + (style === "danger" ? "btn-danger" : "btn-confirm");
  _confirmCallback = onConfirm;
  confirmModal.classList.remove("hidden");
}

function closeConfirmModal() {
  confirmModal.classList.add("hidden");
  _confirmCallback = null;
}

function runConfirm() {
  if (_confirmCallback) _confirmCallback();
  closeConfirmModal();
}

/* ══════════════════════════════════════════════════════════
   Settings modal
   ══════════════════════════════════════════════════════════ */
async function openSettings() {
  const { ok, data } = await apiFetch("/health");
  const providerEl = document.getElementById("settingProvider");
  if (providerEl) {
    providerEl.textContent = ok ? (data.provider || "unknown") : "unknown";
  }
  document.getElementById("settingApiKey").textContent =
    ok && data.api_key_configured ? "✓ Ready" : "✕ Not set";
  document.getElementById("settingModel").textContent =
    ok ? (data.model || "unknown") : "unknown";
  settingsModal.classList.remove("hidden");
}

function closeSettings() {
  settingsModal.classList.add("hidden");
}

/* ══════════════════════════════════════════════════════════
   Clear all conversations
   ══════════════════════════════════════════════════════════ */
function clearAllHistory() {
  openConfirmModal(
    "Clear All History",
    "This will permanently delete every conversation. Are you sure?",
    async () => {
      const { ok } = await apiFetch("/api/conversations", { method: "DELETE" });
      if (ok) {
        showToast("All conversations cleared.", "success");
        startNewChat();
      } else {
        showToast("Could not clear history.", "error");
      }
    },
    "danger"
  );
}

/* ══════════════════════════════════════════════════════════
   Mobile sidebar
   ══════════════════════════════════════════════════════════ */
const sidebar       = document.getElementById("sidebar");
const sidebarOverlay = document.getElementById("sidebarOverlay");

function toggleMobileSidebar() {
  sidebar.classList.toggle("open");
  sidebarOverlay.classList.toggle("visible");
}

function closeMobileSidebar() {
  sidebar.classList.remove("open");
  sidebarOverlay.classList.remove("visible");
}

sidebarOverlay?.addEventListener("click", closeMobileSidebar);

/* ══════════════════════════════════════════════════════════
   Desktop sidebar toggle
   ══════════════════════════════════════════════════════════ */
function toggleDesktopSidebar() {
  document.querySelector(".app").classList.toggle("sidebar-collapsed");
}

/* ══════════════════════════════════════════════════════════
   Close modals on overlay click
   ══════════════════════════════════════════════════════════ */
renameModal?.addEventListener("click", e => {
  if (e.target === renameModal) closeRenameModal();
});

confirmModal?.addEventListener("click", e => {
  if (e.target === confirmModal) closeConfirmModal();
});

settingsModal?.addEventListener("click", e => {
  if (e.target === settingsModal) closeSettings();
});

/* ══════════════════════════════════════════════════════════
   Boot
   ══════════════════════════════════════════════════════════ */
(async function init() {
  showWelcomeScreen();
  await loadConversations();
  updateCharCounter();
  messageInput.focus();
})();


/* ══════════════════════════════════════════════════════════
   Mobile Keyboard Handling
   Ensures input stays visible when keyboard opens
   ══════════════════════════════════════════════════════════ */
(function setupMobileKeyboardHandling() {
  if (!messageInput) return;

  // Detect mobile device
  const isMobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);

  if (!isMobile) return;

  // When input gets focus, scroll to make it visible
  messageInput.addEventListener("focus", () => {
    setTimeout(() => {
      // Scroll the input into view
      messageInput.scrollIntoView({ behavior: "smooth", block: "center" });

      // Also scroll chat area to bottom to show latest messages
      if (chatArea) {
        chatArea.scrollTop = chatArea.scrollHeight;
      }
    }, 300); // Wait for keyboard animation
  });

  // Prevent viewport zoom on input focus (already handled via CSS font-size: 16px)
  // But also handle resize events when keyboard appears/disappears
  let lastHeight = window.innerHeight;

  window.addEventListener("resize", () => {
    const currentHeight = window.innerHeight;

    // If height decreased significantly, keyboard likely opened
    if (lastHeight - currentHeight > 150) {
      setTimeout(() => {
        if (document.activeElement === messageInput) {
          messageInput.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }, 100);
    }

    lastHeight = currentHeight;
  });

  // Handle iOS specific viewport issues
  if (/iPhone|iPad|iPod/i.test(navigator.userAgent)) {
    // Fix for iOS address bar hide/show
    const setVH = () => {
      const vh = window.innerHeight * 0.01;
      document.documentElement.style.setProperty('--vh', `${vh}px`);
    };

    setVH();
    window.addEventListener('resize', setVH);
    window.addEventListener('orientationchange', setVH);
  }

  // Smooth scroll to bottom after sending message
  const originalSendMessage = window.sendMessage;
  if (originalSendMessage) {
    window.sendMessage = async function() {
      await originalSendMessage.call(this);

      setTimeout(() => {
        if (chatArea) {
          chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: "smooth"
          });
        }
      }, 100);
    };
  }
})();


/* ══════════════════════════════════════════════════════════
   Image Generation Options
   ══════════════════════════════════════════════════════════ */
function detectImageCommand(text) {
  return IMAGE_PATTERNS.some(pattern => pattern.test(text));
}

function updateImageOptionsVisibility() {
  const text = messageInput.value.trim();
  if (detectImageCommand(text)) {
    imageOptions.classList.remove('hidden');
  } else {
    imageOptions.classList.add('hidden');
  }
}

// Listen to input changes (already defined above - removed duplicate)
