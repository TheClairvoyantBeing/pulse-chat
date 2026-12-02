/**
 * PulseChat Studio — High-Performance Streaming Client Logic
 * Server-Sent Events (SSE) + Marked.js + Highlight.js + DOMPurify
 */

document.addEventListener("DOMContentLoaded", () => {
  // State
  let currentConversationId = null;
  let isStreaming = false;
  let activeEventSource = null;

  // DOM Elements
  const messagesList = document.getElementById("messages-list");
  const welcomeScreen = document.getElementById("welcome-screen");
  const promptInput = document.getElementById("prompt-input");
  const btnSend = document.getElementById("btn-send");
  const modelSelect = document.getElementById("model-select");
  const conversationList = document.getElementById("conversation-list");
  const btnNewChat = document.getElementById("btn-new-chat");
  const btnThemeToggle = document.getElementById("btn-theme-toggle");
  const streamStats = document.getElementById("stream-stats");
  const speedBadge = document.getElementById("speed-badge");
  const tokensBadge = document.getElementById("tokens-badge");
  const latencyBadge = document.getElementById("latency-badge");
  const btnExport = document.getElementById("btn-export-chat");

  // Settings Elements
  const settingsModal = document.getElementById("settings-modal");
  const btnOpenSettings = document.getElementById("btn-open-settings");
  const btnCloseSettings = document.getElementById("btn-close-settings");
  const btnSaveSettings = document.getElementById("btn-save-settings");
  const inputGroqKey = document.getElementById("input-groq-key");

  // Load Saved Preferences
  inputGroqKey.value = localStorage.getItem("pulse_groq_key") || "";
  const savedTheme = localStorage.getItem("pulse_theme") || "dark";
  document.documentElement.setAttribute("data-theme", savedTheme);

  // Configure Marked
  marked.setOptions({
    highlight: function (code, lang) {
      const language = highlight.getLanguage(lang) ? lang : "plaintext";
      return highlight.highlight(code, { language }).value;
    },
    breaks: true
  });

  // Auto-resize input
  promptInput.addEventListener("input", () => {
    promptInput.style.height = "auto";
    promptInput.style.height = Math.min(promptInput.scrollHeight, 180) + "px";
  });

  // Theme Toggle
  btnThemeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("pulse_theme", next);
  });

  // Settings Handlers
  btnOpenSettings.addEventListener("click", () => settingsModal.style.display = "flex");
  btnCloseSettings.addEventListener("click", () => settingsModal.style.display = "none");
  btnSaveSettings.addEventListener("click", () => {
    localStorage.setItem("pulse_groq_key", inputGroqKey.value.trim());
    settingsModal.style.display = "none";
  });

  // Load Conversations
  async function loadConversations() {
    try {
      const res = await fetch("/api/conversations");
      const convs = await res.json();
      conversationList.innerHTML = "";
      convs.forEach(c => {
        const item = document.createElement("div");
        item.className = `conv-item ${c.id === currentConversationId ? "active" : ""}`;
        item.innerHTML = `
          <span class="conv-title">${escapeHtml(c.title)}</span>
          <button class="btn-delete-conv" data-id="${c.id}" title="Delete">&times;</button>
        `;
        item.querySelector(".conv-title").addEventListener("click", () => switchConversation(c.id));
        item.querySelector(".btn-delete-conv").addEventListener("click", (e) => {
          e.stopPropagation();
          deleteConversation(c.id);
        });
        conversationList.appendChild(item);
      });
    } catch (e) {
      console.warn("Failed to load conversations:", e);
    }
  }

  async function switchConversation(convId) {
    currentConversationId = convId;
    welcomeScreen.style.display = "none";
    messagesList.innerHTML = "";
    loadConversations();
    try {
      const res = await fetch(`/api/conversations/${convId}`);
      const data = await res.json();
      data.messages.forEach(m => appendMessage(m.role, m.content, false));
      scrollToBottom();
    } catch (e) {
      console.error("Error loading chat:", e);
    }
  }

  async function deleteConversation(convId) {
    await fetch(`/api/conversations/${convId}`, { method: "DELETE" });
    if (currentConversationId === convId) {
      currentConversationId = null;
      messagesList.innerHTML = "";
      welcomeScreen.style.display = "block";
    }
    loadConversations();
  }

  btnNewChat.addEventListener("click", () => {
    currentConversationId = null;
    messagesList.innerHTML = "";
    welcomeScreen.style.display = "block";
    promptInput.value = "";
    loadConversations();
  });

  // Quick Prompt click
  document.querySelectorAll(".quick-prompt-card").forEach(card => {
    card.addEventListener("click", () => {
      promptInput.value = card.getAttribute("data-prompt");
      handleSend();
    });
  });

  // Send Message
  promptInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  });
  btnSend.addEventListener("click", handleSend);

  async function handleSend() {
    const text = promptInput.value.trim();
    if (!text || isStreaming) return;

    welcomeScreen.style.display = "none";
    promptInput.value = "";
    promptInput.style.height = "auto";

    appendMessage("user", text, false);
    scrollToBottom();

    // Create AI response bubble
    const aiBubble = appendMessage("assistant", "", true);
    isStreaming = true;
    streamStats.style.display = "flex";

    const startTime = performance.now();
    let tokenCount = 0;
    let accumulatedContent = "";

    try {
      const response = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: currentConversationId,
          message: text,
          model: modelSelect.value,
          api_key: localStorage.getItem("pulse_groq_key") || ""
        })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop(); // keep last incomplete line

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const raw = line.slice(6).trim();
            if (!raw) continue;
            try {
              const data = JSON.parse(raw);
              if (data.type === "start") {
                currentConversationId = data.conversation_id;
                loadConversations();
              } else if (data.type === "token") {
                accumulatedContent += data.content;
                tokenCount++;
                renderBubbleContent(aiBubble, accumulatedContent);
                scrollToBottom();

                // Calculate speed
                const elapsedSec = (performance.now() - startTime) / 1000;
                const tokPerSec = elapsedSec > 0 ? (tokenCount / elapsedSec).toFixed(1) : "0";
                speedBadge.textContent = `⚡ ${tokPerSec} tok/s`;
                tokensBadge.textContent = `${tokenCount} tokens`;
              } else if (data.type === "done") {
                latencyBadge.textContent = `${data.latency_ms} ms`;
              }
            } catch (err) {
              console.warn("Parse error on chunk:", err);
            }
          }
        }
      }
    } catch (e) {
      renderBubbleContent(aiBubble, `*Error connecting to server: ${e.message}*`);
    } finally {
      isStreaming = false;
      setTimeout(() => {
        streamStats.style.display = "none";
      }, 5000);
      loadConversations();
    }
  }

  function appendMessage(role, content, isStreaming) {
    const row = document.createElement("div");
    row.className = `message-row ${role}`;
    const avatar = role === "user" ? "U" : "⚡";
    row.innerHTML = `
      <div class="message-avatar">${avatar}</div>
      <div class="message-bubble"></div>
    `;
    const bubble = row.querySelector(".message-bubble");
    renderBubbleContent(bubble, content);
    messagesList.appendChild(row);
    return bubble;
  }

  function renderBubbleContent(bubble, text) {
    if (!text) {
      bubble.innerHTML = '<span class="cursor">▍</span>';
      return;
    }
    const html = DOMPurify.sanitize(marked.parse(text));
    bubble.innerHTML = html;

    // Attach Copy buttons to pre code blocks
    bubble.querySelectorAll("pre").forEach(pre => {
      if (!pre.querySelector(".code-header")) {
        const header = document.createElement("div");
        header.className = "code-header";
        header.innerHTML = `<span>Code</span><button class="btn-copy-code">Copy</button>`;
        header.querySelector(".btn-copy-code").addEventListener("click", () => {
          const code = pre.querySelector("code").innerText;
          navigator.clipboard.writeText(code);
          header.querySelector(".btn-copy-code").textContent = "Copied!";
          setTimeout(() => header.querySelector(".btn-copy-code").textContent = "Copy", 2000);
        });
        pre.prepend(header);
      }
    });
  }

  // Export to Markdown
  btnExport.addEventListener("click", () => {
    let md = `# PulseChat Studio Export\nDate: ${new Date().toLocaleString()}\n\n`;
    document.querySelectorAll(".message-row").forEach(row => {
      const isUser = row.classList.contains("user");
      const text = row.querySelector(".message-bubble").innerText;
      md += `### ${isUser ? "User" : "Assistant"}:\n${text}\n\n---\n\n`;
    });
    const blob = new Blob([md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `pulsechat_export_${Date.now()}.md`;
    a.click();
    URL.revokeObjectURL(url);
  });

  function scrollToBottom() {
    const chatContainer = document.getElementById("chat-container");
    chatContainer.scrollTop = chatContainer.scrollHeight;
  }

  function escapeHtml(str) {
    return str.replace(/[&<>'"]/g, tag => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
    }[tag] || tag));
  }

  // Initial Load
  loadConversations();
});
