// ─── Auth utilities ────────────────────────────────────────────────────────
// Using sessionStorage instead of localStorage to support multiple accounts per tab

// ─── ADMIN AUTH ───────────────────────────────────────────────────────────────

function requireAdminAuth() {
  const token = sessionStorage.getItem('admin_token');
  // Admin pages are in /admin, so the global login is at ../login.html
  if (!token) { window.location.href = '../login.html'; return false; }
  const nameEl = document.getElementById('admin-name-display');
  if (nameEl) nameEl.textContent = '👤 ' + (sessionStorage.getItem('admin_name') || 'Admin');
  // Build sidebar when DOM is ready
  function buildSidebar() {
    const sidebar = document.querySelector('.admin-sidebar');
    if (sidebar && !sidebar.dataset.built) {
      sidebar.dataset.built = '1';
      const page = location.pathname.split('/').pop();
      const links = [
        ['index.html', '📊', 'Dashboard'],
        ['orders.html', '📋', 'Quản Lý Đơn Hàng'],
        ['tables.html', '🏓', 'Sơ Đồ Bàn'],
        ['menu.html', '🍽', 'Thực Đơn'],
        ['reservations.html', '📅', 'Đặt Bàn'],
        ['employees.html', '👥', 'Nhân Viên'],
        ['loyalty.html', '⭐', 'Loyalty Program'],
      ];
      sidebar.innerHTML =
        '<div class="sidebar-section">Tổng quan</div>' +
        links.map(([href, icon, label]) =>
          `<a href="${href}" class="sidebar-item${page === href ? ' active' : ''}">${icon} ${label}</a>`
        ).join('');
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', buildSidebar);
  } else {
    buildSidebar();
  }
  return true;
}

function clearAllTokens() {
  sessionStorage.removeItem('admin_token');
  sessionStorage.removeItem('admin_name');
  sessionStorage.removeItem('staff_token');
  sessionStorage.removeItem('staff_name');
  sessionStorage.removeItem('staff_emp_id');
  sessionStorage.removeItem('customer_token');
  sessionStorage.removeItem('customer_name');
  sessionStorage.removeItem('customer_phone');
  sessionStorage.removeItem('warehouse_token');
  sessionStorage.removeItem('warehouse_name');
  sessionStorage.removeItem('warehouse_emp_id');
}

function adminLogout() {
  clearAllTokens();
  window.location.href = '../login.html?logout=true';
}

// ─── STAFF AUTH ───────────────────────────────────────────────────────────────

function requireCustomerAuth() {
  const token = sessionStorage.getItem('customer_token');
  if (!token) {
    window.location.href = 'login.html?redirect=' + encodeURIComponent(window.location.pathname);
    return false;
  }
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    if (payload.exp && Date.now() / 1000 > payload.exp) {
      clearAllTokens();
      window.location.href = 'login.html?redirect=' + encodeURIComponent(window.location.pathname);
      return false;
    }
  } catch(e) {
    window.location.href = 'login.html';
    return false;
  }
  return true;
}

function requireStaffAuth() {
  const token = sessionStorage.getItem('staff_token');
  if (!token) { window.location.href = 'login.html'; return false; }
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    if (payload.exp && Date.now() / 1000 > payload.exp) {
      clearAllTokens();
      window.location.href = 'login.html';
      return false;
    }
  } catch(e) {
    window.location.href = 'login.html';
    return false;
  }
  return true;
}

function getStaffInfo() {
  const token = sessionStorage.getItem('staff_token');
  if (!token) return null;
  const name  = sessionStorage.getItem('staff_name');
  const empId = sessionStorage.getItem('staff_emp_id');
  // Đọc emp_role thực (chef, waiter, cashier...) từ JWT payload
  let role = null;
  try { role = JSON.parse(atob(token.split('.')[1])).emp_role || null; } catch(e) {}
  return { token, name, emp_id: empId ? parseInt(empId) : null, role };
}

function staffLogout() {
  clearAllTokens();
  window.location.href = 'login.html?logout=true';
}

// ─── CUSTOMER AUTH ────────────────────────────────────────────────────────────

function getCustomerInfo() {
  const token = sessionStorage.getItem('customer_token');
  const name  = sessionStorage.getItem('customer_name');
  return token ? { token, name } : null;
}

function customerLogout() {
  clearAllTokens();
  window.location.href = 'login.html?logout=true';
}

// ─── WAREHOUSE AUTH ──────────────────────────────────────────────────

function requireWarehouseAuth() {
  const token = sessionStorage.getItem('warehouse_token');
  if (!token) { window.location.href = '../login.html'; return false; }
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    if (payload.exp && Date.now() / 1000 > payload.exp) {
      clearAllTokens();
      window.location.href = '../login.html';
      return false;
    }
  } catch(e) {
    window.location.href = '../login.html';
    return false;
  }
  const nameEl = document.getElementById('warehouse-name-display');
  if (nameEl) nameEl.textContent = '🏗️ ' + (sessionStorage.getItem('warehouse_name') || 'Quản Lý Kho');
  return true;
}

function getWarehouseInfo() {
  const token = sessionStorage.getItem('warehouse_token');
  const name  = sessionStorage.getItem('warehouse_name');
  const empId = sessionStorage.getItem('warehouse_emp_id');
  return token ? { token, name, emp_id: empId ? parseInt(empId) : null } : null;
}

function warehouseLogout() {
  clearAllTokens();
  window.location.href = '../login.html?logout=true';
}

/**
 * Render customer auth button in navbar (customer-facing pages only)
 */
function renderCustomerAuthButton(containerId = 'customer-auth-btn') {
  const container = document.getElementById(containerId);
  if (!container) return;

  const customer = getCustomerInfo();
  const staff = getStaffInfo();
  const adminName = sessionStorage.getItem('admin_name');
  const adminToken = sessionStorage.getItem('admin_token');

  let activeRole = null;
  let activeName = '';
  let logoutFn = '';

  if (customer) {
    activeRole = 'Khách';
    activeName = customer.name;
    logoutFn = 'customerLogout()';
  } else if (staff) {
    activeRole = 'Nhân viên';
    activeName = staff.name;
    logoutFn = 'staffLogout()';
  } else if (adminToken) {
    activeRole = 'Quản lý';
    activeName = adminName || 'Admin';
    logoutFn = 'adminLogout()';
  }

  if (activeRole) {
    let portalBtn = '';
    if (adminToken) {
      portalBtn = `<a href="admin/index.html" class="btn btn-gold btn-sm" style="margin-right:8px">🛠️ Quản trị</a>`;
    } else if (staff) {
      portalBtn = `<a href="staff.html" class="btn btn-gold btn-sm" style="margin-right:8px">👨‍🍳 Cổng NV</a>`;
    }

    container.innerHTML = `
      <div style="display:flex;align-items:center;gap:10px">
        ${portalBtn}
        <span style="font-size:0.875rem;color:var(--gold)">👤 ${activeName} (${activeRole})</span>
        <button class="btn btn-outline btn-sm" onclick="${logoutFn}">🔓 Đăng xuất</button>
      </div>`;
  } else {
    container.innerHTML = `<a href="login.html" class="btn btn-outline btn-sm">🔑 Đăng nhập</a>`;
  }
}

// Auto-run on DOM load for customer pages
document.addEventListener('DOMContentLoaded', () => {
  renderCustomerAuthButton('customer-auth-btn');
});
