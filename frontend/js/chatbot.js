// ─── AI Chatbot Widget ─────────────────────────────────────────────────────
const SESSION_ID = 'session_' + Math.random().toString(36).substr(2, 9);
let chatIsOpen = false;

function initChatbot() {
  const toggleBtn = document.getElementById('chatbot-toggle');
  const window_   = document.getElementById('chatbot-window');
  const closeBtn  = document.getElementById('chatbot-close');
  const input     = document.getElementById('chat-input');
  const sendBtn   = document.getElementById('chat-send');
  const messages  = document.getElementById('chat-messages');

  if (!toggleBtn) return;

  toggleBtn.addEventListener('click', () => {
    chatIsOpen = !chatIsOpen;
    window_.classList.toggle('open', chatIsOpen);
    if (chatIsOpen && messages.children.length === 0) {
      addBotMessage(`Xin chào! Tôi là **Aria** 👋, trợ lý AI của nhà hàng Golden Lotus. Tôi có thể giúp bạn:\n- 🍽️ Xem và tư vấn thực đơn\n- 📅 Đặt bàn\n- 🔍 Tra cứu trạng thái đơn hàng\n- 💎 Kiểm tra điểm & hạng thẻ thành viên\n- 🎁 Xem phần thưởng có thể đổi điểm\n\nBạn cần hỗ trợ gì ạ?`);
    }
  });

  closeBtn?.addEventListener('click', () => {
    chatIsOpen = false;
    window_.classList.remove('open');
  });

  async function sendMessage() {
    const text = input.value.trim();
    if (!text) return;

    addUserMessage(text);
    input.value = '';
    showTyping();

    try {
      const res = await fetch('http://localhost:8000/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: SESSION_ID })
      });
      const data = await res.json();
      removeTyping();
      addBotMessage(data.response);
    } catch (e) {
      removeTyping();
      addBotMessage('Xin lỗi, không thể kết nối đến AI. Vui lòng thử lại!');
    }
  }

  sendBtn?.addEventListener('click', sendMessage);
  input?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });
}

function addUserMessage(text) {
  const messages = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = 'chat-msg user';
  div.innerHTML = `<div class="msg-bubble">${escapeHtml(text)}</div>`;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function addBotMessage(text) {
  const messages = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = 'chat-msg bot';
  // Simple markdown: **bold**, newlines
  const formatted = text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-bubble">${formatted}</div>`;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function showTyping() {
  const messages = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = 'chat-msg bot';
  div.id = 'typing-indicator';
  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-bubble">
      <div class="typing-indicator">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function removeTyping() {
  document.getElementById('typing-indicator')?.remove();
}

function escapeHtml(str) {
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

document.addEventListener('DOMContentLoaded', initChatbot);
