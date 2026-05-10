// Determine API_BASE dynamically based on environment
const API_BASE = (() => {
  const protocol = window.location.protocol;
  const hostname = window.location.hostname;
  const isDevelopment = hostname === 'localhost' || hostname === '127.0.0.1';
  
  if (isDevelopment) {
    // Development: same host, port 8000
    return `${protocol}//localhost:8000`;
  } else {
    // Production: same host, same port (proxied by Nginx)
    return `${protocol}//${hostname}${window.location.port ? ':' + window.location.port : ''}`;
  }
})();

console.log('API Base URL:', API_BASE);

async function apiCall(method, path, body = null) {
  const options = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body) options.body = JSON.stringify(body);
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let errData = await res.json().catch(() => ({}));
    let errMsg = errData.detail;
    if (typeof errMsg === 'object') errMsg = JSON.stringify(errMsg);
    throw new Error(errMsg || `Lỗi ${res.status}`);
  }
  return res.json();
}

const api = {
  get: (path) => apiCall('GET', path),
  post: (path, body) => apiCall('POST', path, body),
  put: (path, body) => apiCall('PUT', path, body),
  patch: (path, body) => apiCall('PATCH', path, body),
  delete: (path, body = null) => apiCall('DELETE', path, body),
};

// ─── Toast notifications ──────────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icon = type === 'success' ? '✅' : type === 'error' ? '❌' : 'ℹ️';
  toast.innerHTML = `<strong>${icon}</strong> ${message}`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(40px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// ─── Format helpers ───────────────────────────────────────────────
function formatPrice(amount) {
  return new Intl.NumberFormat('vi-VN').format(amount) + 'đ';
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  return d.toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' });
}

function getStatusBadge(status) {
  const map = {
    available: ['available', '🟢 Trống'],
    occupied:  ['occupied',  '🔴 Đang dùng'],
    reserved:  ['reserved',  '🟡 Đặt trước'],
    pending:   ['pending',   '⏳ Chờ'],
    confirmed: ['pending',   '✅ Xác nhận'],
    preparing: ['preparing', '👨‍🍳 Chế biến'],
    served:    ['served',    '🍽️ Đã phục vụ'],
    paid:      ['paid',      '💰 Thanh toán'],
    cancelled: ['cancelled', '❌ Đã hủy'],
    completed: ['paid',      '✅ Hoàn thành'],
  };
  const [cls, text] = map[status] || ['pending', status];
  return `<span class="badge badge-${cls}">${text}</span>`;
}
