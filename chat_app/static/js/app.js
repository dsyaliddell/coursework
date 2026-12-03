// Централизованное состояние клиента
const state = {
  user: null,
  chats: [],
  activeChatId: null,
  messages: [],
  pollTimer: null,
  searchQuery: "",
};

const els = {
  currentUserLabel: document.getElementById("current-user-label"),
  logoutBtn: document.getElementById("logout-btn"),
  chatControls: document.getElementById("chat-controls"),
  chatSearchInput: document.getElementById("chat-search-input"),
  openCreateChatBtn: document.getElementById("open-create-chat-btn"),
  chatsList: document.getElementById("chats-list"),
  authSection: document.getElementById("auth-section"),
  tabLogin: document.getElementById("tab-login"),
  tabRegister: document.getElementById("tab-register"),
  loginForm: document.getElementById("login-form"),
  registerForm: document.getElementById("register-form"),
  authError: document.getElementById("auth-error"),
  chatSection: document.getElementById("chat-section"),
  activeChatTitle: document.getElementById("active-chat-title"),
  activeChatMeta: document.getElementById("active-chat-meta"),
  messageSearchInput: document.getElementById("message-search-input"),
  loadOlderBtn: document.getElementById("load-older-btn"),
  messagesList: document.getElementById("messages-list"),
  messageForm: document.getElementById("message-form"),
  messageInput: document.getElementById("message-input"),
  createChatDialog: document.getElementById("create-chat-dialog"),
  createChatForm: document.getElementById("create-chat-form"),
  chatIsGroup: document.getElementById("chat-is-group"),
  chatTitleLabel: document.getElementById("chat-title-label"),
  cancelCreateChatBtn: document.getElementById("cancel-create-chat-btn"),
};

/**
 * Выполняет JSON-запрос к REST API и выбрасывает ошибку с текстом сервера при статусе >= 400
 */
async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Ошибка запроса (${response.status})`);
  }
  return data;
}

/**
 * Gользовательский текст перед вставкой в HTML (защита от XSS)
 */
function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function setAuthError(message = "") {
  els.authError.textContent = message;
}

function renderAuthState() {
  const isAuthenticated = Boolean(state.user && state.user.role && state.user.role !== "guest");

  if (!isAuthenticated) {
    els.currentUserLabel.textContent = "Гость";
    els.logoutBtn.classList.add("hidden");
    els.chatControls.classList.add("hidden");
    els.authSection.classList.remove("hidden");
    els.chatSection.classList.add("hidden");
    els.chatsList.innerHTML = "";
    stopPolling();
    return;
  }

  els.currentUserLabel.textContent = `${state.user.username} (${state.user.role})`;
  els.logoutBtn.classList.remove("hidden");
  els.chatControls.classList.remove("hidden");
  els.authSection.classList.add("hidden");
  els.chatSection.classList.remove("hidden");
  setAuthError("");
}

function renderChats() {
  els.chatsList.innerHTML = "";
  if (!state.chats.length) {
    els.chatsList.innerHTML = '<li class="muted">Чатов пока нет</li>';
    return;
  }

  for (const chat of state.chats) {
    const li = document.createElement("li");
    li.className = `chat-item ${chat.id === state.activeChatId ? "active" : ""}`;
    const title = chat.title || `Личный чат #${chat.id}`;
    const preview = chat.last_message || "Сообщений пока нет";
    li.innerHTML = `
      <div class="chat-item-title">${escapeHtml(title)}</div>
      <div class="chat-item-preview">${escapeHtml(preview)}</div>
    `;
    li.addEventListener("click", () => selectChat(chat.id));
    els.chatsList.appendChild(li);
  }
}

function renderMessages() {
  els.messagesList.innerHTML = "";
  const activeChat = state.chats.find((c) => c.id === state.activeChatId);

  if (!activeChat) {
    els.activeChatTitle.textContent = "Выберите чат";
    els.activeChatMeta.textContent = "";
    els.loadOlderBtn.classList.add("hidden");
    return;
  }

  els.activeChatTitle.textContent = activeChat.title || `Личный чат #${activeChat.id}`;
  els.activeChatMeta.textContent = activeChat.is_group ? "Групповой чат" : "Личный чат";
  els.loadOlderBtn.classList.toggle("hidden", state.messages.length < 30);

  for (const msg of state.messages) {
    const isOwn = state.user && msg.sender_id === state.user.id;
    const canManage = isOwn || (state.user && state.user.role === "admin");
    const editedBadge = msg.is_edited ? " · изм." : "";

    const card = document.createElement("article");
    card.className = `message-card ${isOwn ? "own" : ""}`;
    card.innerHTML = `
      <div class="message-meta">
        <strong>${escapeHtml(msg.sender_username || `User #${msg.sender_id}`)}</strong>
        <span>${escapeHtml((msg.created_at || "").slice(0, 16).replace("T", " "))}${editedBadge}</span>
      </div>
      <div>${escapeHtml(msg.content)}</div>
      ${
        canManage
          ? `<div class="message-actions">
               <button type="button" data-action="edit" data-id="${msg.id}">Редактировать</button>
               <button type="button" data-action="delete" data-id="${msg.id}">Удалить</button>
             </div>`
          : ""
      }
    `;
    els.messagesList.appendChild(card);
  }
}

async function loadCurrentUser() {
  const data = await apiRequest("/api/auth/me");
  state.user = data.user;
  renderAuthState();
  if (state.user && state.user.role !== "guest") {
    await loadChats();
  }
}

async function loadChats() {
  const params = new URLSearchParams();
  if (state.searchQuery) {
    params.set("search", state.searchQuery);
  }
  const qs = params.toString() ? `?${params.toString()}` : "";
  const data = await apiRequest(`/api/chats${qs}`);
  state.chats = data.chats || [];
  renderChats();
}

async function selectChat(chatId) {
  state.activeChatId = chatId;
  els.messageSearchInput.value = "";
  renderChats();

  const data = await apiRequest(`/api/chats/${chatId}/messages?limit=30`);
  state.messages = data.messages || [];
  renderMessages();
  scrollMessagesToBottom();
  startPolling();
}

async function loadOlderMessages() {
  if (!state.activeChatId || !state.messages.length) return;
  const oldestId = state.messages[0].id;
  const data = await apiRequest(
    `/api/chats/${state.activeChatId}/messages?limit=30&before_id=${oldestId}`
  );
  const older = data.messages || [];
  if (older.length) {
    state.messages = [...older, ...state.messages];
    renderMessages();
  } else {
    els.loadOlderBtn.classList.add("hidden");
  }
}

async function pollNewMessages() {
  if (!state.activeChatId || !state.messages.length) return;
  const lastId = state.messages[state.messages.length - 1].id;
  try {
    const data = await apiRequest(
      `/api/chats/${state.activeChatId}/messages?after_id=${lastId}&limit=50`
    );
    const fresh = data.messages || [];
    if (fresh.length) {
      state.messages = [...state.messages, ...fresh];
      renderMessages();
      scrollMessagesToBottom();
      await loadChats();
    }
  } catch {
    // Ошибки фонового опроса не прерывают работу
  }
}

function startPolling() {
  stopPolling();
  state.pollTimer = setInterval(pollNewMessages, 2500);
}

function stopPolling() {
  if (state.pollTimer) {
    clearInterval(state.pollTimer);
    state.pollTimer = null;
  }
}

function scrollMessagesToBottom() {
  els.messagesList.parentElement.scrollTop = els.messagesList.parentElement.scrollHeight;
}

/* Обработчики событий UI */
els.tabLogin.addEventListener("click", () => {
  els.tabLogin.classList.add("active");
  els.tabRegister.classList.remove("active");
  els.loginForm.classList.remove("hidden");
  els.registerForm.classList.add("hidden");
  setAuthError("");
});

els.tabRegister.addEventListener("click", () => {
  els.tabRegister.classList.add("active");
  els.tabLogin.classList.remove("active");
  els.registerForm.classList.remove("hidden");
  els.loginForm.classList.add("hidden");
  setAuthError("");
});

els.loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAuthError("");
  const formData = new FormData(els.loginForm);
  try {
    const data = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        login: formData.get("login"),
        password: formData.get("password"),
      }),
    });
    state.user = data.user;
    els.loginForm.reset();
    renderAuthState();
    await loadChats();
  } catch (err) {
    setAuthError(err.message);
  }
});

els.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  setAuthError("");
  const formData = new FormData(els.registerForm);
  try {
    const data = await apiRequest("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        email: formData.get("email"),
        username: formData.get("username"),
        password: formData.get("password"),
      }),
    });
    state.user = data.user;
    els.registerForm.reset();
    renderAuthState();
    await loadChats();
  } catch (err) {
    setAuthError(err.message);
  }
});

els.logoutBtn.addEventListener("click", async () => {
  await apiRequest("/api/auth/logout", { method: "POST" });
  state.user = null;
  state.chats = [];
  state.activeChatId = null;
  state.messages = [];
  renderAuthState();
});

els.chatSearchInput.addEventListener("input", async (e) => {
  state.searchQuery = e.target.value;
  await loadChats();
});

els.messageSearchInput.addEventListener("input", async (e) => {
  if (!state.activeChatId) return;
  const q = e.target.value.trim();
  const url = q
    ? `/api/chats/${state.activeChatId}/messages?q=${encodeURIComponent(q)}&limit=50`
    : `/api/chats/${state.activeChatId}/messages?limit=30`;
  const data = await apiRequest(url);
  state.messages = data.messages || [];
  renderMessages();
});

els.loadOlderBtn.addEventListener("click", loadOlderMessages);

els.messageForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.activeChatId) return;
  const content = els.messageInput.value.trim();
  if (!content) return;

  try {
    const data = await apiRequest(`/api/chats/${state.activeChatId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
    });
    state.messages.push(data.message);
    els.messageInput.value = "";
    renderMessages();
    scrollMessagesToBottom();
    await loadChats();
  } catch (err) {
    alert(err.message);
  }
});

els.messagesList.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const messageId = Number(btn.dataset.id);
  const action = btn.dataset.action;

  if (action === "edit") {
    const existing = state.messages.find((m) => m.id === messageId);
    const nextText = prompt("Новый текст сообщения:", existing ? existing.content : "");
    if (nextText === null) return;
    try {
      const data = await apiRequest(`/api/messages/${messageId}`, {
        method: "PATCH",
        body: JSON.stringify({ content: nextText }),
      });
      state.messages = state.messages.map((m) =>
        m.id === messageId ? { ...m, ...data.message } : m
      );
      renderMessages();
    } catch (err) {
      alert(err.message);
    }
  } else if (action === "delete") {
    if (!confirm("Удалить сообщение?")) return;
    try {
      await apiRequest(`/api/messages/${messageId}`, { method: "DELETE" });
      state.messages = state.messages.filter((m) => m.id !== messageId);
      renderMessages();
    } catch (err) {
      alert(err.message);
    }
  }
});

/* Управление модальным окном создания чата */
els.openCreateChatBtn.addEventListener("click", () => {
  els.createChatForm.reset();
  els.chatTitleLabel.classList.add("hidden");
  els.createChatDialog.showModal();
});

els.cancelCreateChatBtn.addEventListener("click", () => {
  els.createChatDialog.close();
});

els.chatIsGroup.addEventListener("change", () => {
  els.chatTitleLabel.classList.toggle("hidden", !els.chatIsGroup.checked);
});

els.createChatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const formData = new FormData(els.createChatForm);
  const isGroup = Boolean(formData.get("is_group"));
  const title = formData.get("title") || null;
  const memberIds = String(formData.get("member_ids") || "")
    .split(",")
    .map((s) => Number(s.trim()))
    .filter((n) => Number.isInteger(n) && n > 0);

  try {
    const data = await apiRequest("/api/chats", {
      method: "POST",
      body: JSON.stringify({ title, is_group: isGroup, member_ids: memberIds }),
    });
    els.createChatDialog.close();
    await loadChats();
    await selectChat(data.chat.id);
  } catch (err) {
    alert(err.message);
  }
});

// Инициализация приложения при загрузке страницы
loadCurrentUser().catch((err) => console.error("Ошибка инициализации:", err));