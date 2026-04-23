import codecs

html_content = """<!DOCTYPE html>
<html lang="vi">

<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Loyalty Program – Admin | Golden Lotus</title>
  <link rel="stylesheet" href="../css/style.css">
  <style>
    .admin-layout { display: flex; min-height: 100vh; padding-top: 80px }
    .admin-sidebar { width: 240px; flex-shrink: 0; background: rgba(10, 10, 18, 0.95); border-right: 1px solid var(--border-glass); padding: 24px 0; position: fixed; top: 80px; bottom: 0; left: 0; overflow-y: auto; z-index: 100 }
    .sidebar-section { padding: 8px 16px 4px; font-size: .7rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px }
    .sidebar-item { display: flex; align-items: center; gap: 10px; padding: 10px 20px; color: var(--text-secondary); text-decoration: none; font-size: .875rem; font-weight: 500; transition: var(--transition-fast); border-left: 2px solid transparent; margin: 2px 0 }
    .sidebar-item:hover, .sidebar-item.active { color: var(--gold); background: rgba(240, 168, 48, 0.08); border-left-color: var(--gold) }
    .admin-main { margin-left: 240px; flex: 1; padding: 32px }
    .stat-card { padding: 24px; border-radius: var(--radius-lg); background: var(--bg-card); border: 1px solid var(--border-glass); transition: var(--transition) }
    .stat-card:hover { border-color: var(--border-hover); transform: translateY(-2px) }
    .stat-icon { font-size: 2rem; margin-bottom: 12px }
    .stat-value { font-size: 1.8rem; font-weight: 800; font-family: 'Playfair Display', serif }
    .stat-label { font-size: .8rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: .5px; margin-top: 4px }
    .tab-bar { display: flex; gap: 4px; background: rgba(255, 255, 255, 0.04); border: 1px solid var(--border-glass); border-radius: var(--radius-lg); padding: 4px; margin-bottom: 32px }
    .tab-btn { flex: 1; padding: 10px 16px; border: none; background: transparent; color: var(--text-secondary); border-radius: var(--radius-md); cursor: pointer; font-family: 'Inter', sans-serif; font-size: .875rem; font-weight: 500; transition: var(--transition-fast) }
    .tab-btn.active { background: rgba(240, 168, 48, 0.15); color: var(--gold); font-weight: 700 }
    .tab-pane { display: none }
    .tab-pane.active { display: block }
    .tier-badge { display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 50px; font-size: .75rem; font-weight: 700; text-transform: uppercase }
    .tier-bronze { background: rgba(205, 127, 50, 0.15); color: #cd7f32; border: 1px solid rgba(205, 127, 50, 0.3) }
    .tier-silver { background: rgba(192, 192, 192, 0.15); color: #c0c0c0; border: 1px solid rgba(192, 192, 192, 0.3) }
    .tier-gold { background: rgba(240, 168, 48, 0.15); color: #f0a830; border: 1px solid rgba(240, 168, 48, 0.3) }
    .tier-vip { background: rgba(116, 192, 252, 0.15); color: #74c0fc; border: 1px solid rgba(116, 192, 252, 0.3) }
    .data-table { width: 100%; border-collapse: collapse }
    .data-table th { padding: 10px 14px; text-align: left; font-size: .75rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; border-bottom: 1px solid var(--border-glass) }
    .data-table td { padding: 12px 14px; border-bottom: 1px solid rgba(255, 255, 255, 0.04); font-size: .875rem; vertical-align: middle }
    .data-table tr:hover td { background: rgba(255, 255, 255, 0.03) }
    .reward-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px }
    .reward-card { background: var(--bg-card); border: 1px solid var(--border-glass); border-radius: var(--radius-lg); padding: 20px; transition: var(--transition) }
    .reward-card:hover { border-color: var(--border-hover) }
    .reward-emoji { font-size: 2.5rem; margin-bottom: 12px }
    .reward-points { font-size: 1.4rem; font-weight: 800; color: var(--gold) }
    .config-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px }
    .modal-overlay { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.75); backdrop-filter: blur(10px); z-index: 2000; display: flex; align-items: center; justify-content: center; padding: 20px }
    .modal { background: rgba(18, 18, 28, 0.99); border: 1px solid var(--border-glass); border-radius: var(--radius-xl); padding: 32px; max-width: 480px; width: 100%; box-shadow: var(--shadow-strong) }
    .tier-bars { display: flex; flex-direction: column; gap: 10px }
    .tier-bar-row { display: flex; align-items: center; gap: 12px }
    .tier-bar-label { width: 60px; font-size: .8rem; font-weight: 600 }
    .tier-bar-track { flex: 1; height: 8px; background: rgba(255, 255, 255, 0.08); border-radius: 4px; overflow: hidden }
    .tier-bar-fill { height: 100%; border-radius: 4px; transition: width 0.6s }
    .tier-bar-num { width: 30px; text-align: right; font-size: .8rem; color: var(--text-muted) }
    .drawer { position: fixed; right: 0; top: 0; bottom: 0; width: 480px; background: rgba(12, 12, 20, 0.98); backdrop-filter: blur(30px); border-left: 1px solid var(--border-glass); z-index: 1500; padding: 32px; overflow-y: auto; transform: translateX(100%); transition: transform 0.35s cubic-bezier(0.4, 0, 0.2, 1) }
    .drawer.open { transform: translateX(0) }
  </style>
</head>

<body>
  <nav class="navbar">
    <a href="../index.html" class="navbar-brand"><span class="logo-icon">🌸</span><span class="logo-text">Golden Lotus</span></a>
    <ul class="navbar-nav">
      <li><span id="admin-name-display" style="color:var(--gold);font-weight:600;padding:8px 16px">Admin</span></li>
      <li><button class="btn btn-outline btn-sm" onclick="adminLogout()">Đăng xuất</button></li>
    </ul>
  </nav>

  <div class="admin-layout">
    <aside class="admin-sidebar">
    </aside>

    <main class="admin-main">
      <div style="margin-bottom:28px">
        <h1>🌟 Loyalty Program</h1>
        <p>Quản lý chương trình tích điểm khách hàng thân thiết</p>
      </div>

      <!-- Tab bar -->
      <div class="tab-bar">
        <button class="tab-btn active" onclick="switchTab('dashboard', this)">📊 Dashboard</button>
        <button class="tab-btn" onclick="switchTab('config', this)">⚙️ Cấu hình</button>
        <button class="tab-btn" onclick="switchTab('rewards', this)">🎁 Phần thưởng</button>
        <button class="tab-btn" onclick="switchTab('members', this)">👥 Thành viên</button>
      </div>

      <!-- Tab: Dashboard -->
      <div id="tab-dashboard" class="tab-pane active">
        <div class="grid-4 mb-3">
          <div class="stat-card">
            <div class="stat-icon">👥</div>
            <div class="stat-value text-gradient" id="stat-members">-</div>
            <div class="stat-label">Tổng thành viên</div>
          </div>
          <div class="stat-card">
            <div class="stat-icon">🪙</div>
            <div class="stat-value text-gradient" id="stat-issued">-</div>
            <div class="stat-label">Điểm đã phát</div>
          </div>
          <div class="stat-card">
            <div class="stat-icon">🎁</div>
            <div class="stat-value text-gradient" id="stat-redeemed">-</div>
            <div class="stat-label">Điểm đã đổi</div>
          </div>
          <div class="stat-card">
            <div class="stat-icon">⭐</div>
            <div class="stat-value text-gradient" id="stat-vip">-</div>
            <div class="stat-label">Thành viên VIP</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="glass" style="padding:24px">
            <h3 class="mb-3">📈 Phân bổ hạng thành viên</h3>
            <div class="tier-bars" id="tier-bars"></div>
          </div>
          <div class="glass" style="padding:24px">
            <h3 class="mb-3">🏆 Top 5 thành viên</h3>
            <div id="top-members"></div>
          </div>
        </div>
      </div>

      <!-- Tab: Config -->
      <div id="tab-config" class="tab-pane">
        <div class="glass" style="padding:32px;max-width:700px">
          <h3 class="mb-3">⚙️ Cấu hình tích điểm</h3>
          <div class="config-grid">
            <div class="form-group">
              <label class="form-label">💰 Chi tiêu / 1 điểm (VNĐ)</label>
              <input type="number" class="form-control" id="cfg-spend" placeholder="10000" min="1000" step="1000">
              <small style="color:var(--text-muted);font-size:.75rem">VD: 10000 = cứ 10.000đ được 1 điểm</small>
            </div>
            <div class="form-group">
              <label class="form-label">🎂 Điểm thưởng sinh nhật</label>
              <input type="number" class="form-control" id="cfg-birthday" placeholder="100" min="0">
            </div>
          </div>
          <h4 style="margin:20px 0 16px;color:var(--text-secondary)">⭐ Ngưỡng hạng thành viên</h4>
          <div class="config-grid">
            <div class="form-group">
              <label class="form-label"><span class="tier-badge tier-bronze">Bronze</span> — Từ (điểm)</label>
              <input type="number" class="form-control" value="0" disabled style="opacity:0.5">
            </div>
            <div class="form-group">
              <label class="form-label"><span class="tier-badge tier-silver">Silver</span> — Từ (điểm)</label>
              <input type="number" class="form-control" id="cfg-silver" placeholder="500" min="1">
            </div>
            <div class="form-group">
              <label class="form-label"><span class="tier-badge tier-gold">Gold</span> — Từ (điểm)</label>
              <input type="number" class="form-control" id="cfg-gold" placeholder="2000" min="1">
            </div>
            <div class="form-group">
              <label class="form-label"><span class="tier-badge tier-vip">VIP</span> — Từ (điểm)</label>
              <input type="number" class="form-control" id="cfg-vip" placeholder="5000" min="1">
            </div>
          </div>
          <button class="btn btn-gold" onclick="saveConfig()">💾 Lưu cấu hình</button>
        </div>
      </div>

      <!-- Tab: Rewards -->
      <div id="tab-rewards" class="tab-pane">
        <div class="flex-between mb-3">
          <h3>🎁 Danh sách phần thưởng</h3>
          <button class="btn btn-gold" onclick="openRewardModal()">+ Thêm phần thưởng</button>
        </div>
        <div class="reward-grid" id="reward-list"></div>
      </div>

      <!-- Tab: Members -->
      <div id="tab-members" class="tab-pane">
        <div class="flex-between mb-3">
          <h3>👥 Danh sách thành viên</h3>
          <input type="text" class="form-control" style="width:240px" placeholder="🔍 Tìm theo tên / SĐT" id="member-search" oninput="filterMembers()">
        </div>
        <div class="glass" style="padding:0;overflow:hidden">
          <table class="data-table">
            <thead>
              <tr>
                <th>Thành viên</th>
                <th>Số điện thoại</th>
                <th>Hạng</th>
                <th style="text-align:right">Điểm hiện có</th>
                <th style="text-align:right">Tổng điểm</th>
                <th>Ngày tham gia</th>
                <th></th>
              </tr>
            </thead>
            <tbody id="member-table-body"></tbody>
          </table>
        </div>
      </div>
    </main>
  </div>

  <!-- Reward Modal -->
  <div id="reward-modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.75);backdrop-filter:blur(10px);z-index:2000;align-items:center;justify-content:center;padding:20px" onclick="closeRewardModal(event)">
    <div class="modal" onclick="event.stopPropagation()">
      <h3 class="mb-3" id="reward-modal-title">🎁 Thêm phần thưởng</h3>
      <input type="hidden" id="reward-edit-id">
      <div class="form-group">
        <label class="form-label">Tên phần thưởng</label>
        <input type="text" class="form-control" id="rw-name" placeholder="VD: Voucher giảm 50.000đ">
      </div>
      <div class="form-group">
        <label class="form-label">Mô tả</label>
        <input type="text" class="form-control" id="rw-desc" placeholder="Mô tả chi tiết...">
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
        <div class="form-group">
          <label class="form-label">Biểu tượng (emoji)</label>
          <input type="text" class="form-control" id="rw-emoji" placeholder="🎁" maxlength="5">
        </div>
        <div class="form-group">
          <label class="form-label">Điểm cần đổi</label>
          <input type="number" class="form-control" id="rw-points" placeholder="200" min="1">
        </div>
        <div class="form-group">
          <label class="form-label">Loại phần thưởng</label>
          <select class="form-control" id="rw-type">
            <option value="voucher">🎟️ Voucher tiền mặt</option>
            <option value="free_item">🍽️ Món miễn phí</option>
            <option value="discount">% Giảm giá</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Giá trị (VNĐ hoặc %)</label>
          <input type="number" class="form-control" id="rw-value" placeholder="50000">
        </div>
        <div class="form-group">
          <label class="form-label">Hạng tối thiểu</label>
          <select class="form-control" id="rw-tier">
            <option value="bronze">🥉 Bronze</option>
            <option value="silver">🥈 Silver</option>
            <option value="gold">🥇 Gold</option>
            <option value="vip">💎 VIP</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Số lượng (-1 = vô hạn)</label>
          <input type="number" class="form-control" id="rw-stock" value="-1">
        </div>
      </div>
      <div style="display:flex;gap:12px;margin-top:8px">
        <button class="btn btn-gold" style="flex:1" onclick="saveReward()">💾 Lưu</button>
        <button class="btn btn-outline" onclick="document.getElementById('reward-modal').style.display='none'">Hủy</button>
      </div>
    </div>
  </div>

  <!-- Member Drawer -->
  <div class="drawer" id="member-drawer">
    <div class="flex-between mb-3">
      <h3>📜 Lịch sử điểm</h3>
      <button class="btn btn-outline btn-sm" onclick="closeDrawer()">❌ Đóng</button>
    </div>
    <div id="drawer-member-info" class="mb-3"></div>
    <div id="drawer-admin-controls" class="glass mb-3" style="padding:16px; border-color:var(--gold);"></div>
    <div id="drawer-transactions"></div>
  </div>

  <script src="../js/api.js"></script>
  <script src="../js/auth.js"></script>
  <script>
    requireAdminAuth();

    let allMembers = [];
    let editingRewardId = null;

    function switchTab(name, el) {
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('tab-' + name).classList.add('active');
      el.classList.add('active');
      if (name === 'dashboard') loadDashboard();
      else if (name === 'config') loadConfig();
      else if (name === 'rewards') loadRewards();
      else if (name === 'members') loadMembers();
    }

    async function loadDashboard() {
      try {
        const d = await api.get('/loyalty/admin/dashboard');
        document.getElementById('stat-members').textContent = d.total_members;
        document.getElementById('stat-issued').textContent = d.total_points_issued.toLocaleString('vi-VN');
        document.getElementById('stat-redeemed').textContent = d.total_points_redeemed.toLocaleString('vi-VN');
        document.getElementById('stat-vip').textContent = d.tier_stats.vip || 0;

        const total = Object.values(d.tier_stats).reduce((a, b) => a + b, 0) || 1;
        const tierColors = { bronze: '#cd7f32', silver: '#c0c0c0', gold: '#f0a830', vip: '#74c0fc' };
        const tierLabels = { bronze: '🥉 Bronze', silver: '🥈 Silver', gold: '🥇 Gold', vip: '💎 VIP' };
        document.getElementById('tier-bars').innerHTML = Object.entries(d.tier_stats).map(([tier, count]) => `
          <div class="tier-bar-row">
            <div class="tier-bar-label" style="color:${tierColors[tier]}">${tierLabels[tier]}</div>
            <div class="tier-bar-track">
              <div class="tier-bar-fill" style="width:${(count / total * 100).toFixed(1)}%;background:${tierColors[tier]}"></div>
            </div>
            <div class="tier-bar-num">${count}</div>
          </div>`).join('');

        document.getElementById('top-members').innerHTML = d.top_members.length
          ? d.top_members.map((m, i) => `
            <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
              <div style="width:28px;height:28px;border-radius:50%;background:rgba(240,168,48,.15);color:var(--gold);display:flex;align-items:center;justify-content:center;font-size:.75rem;font-weight:700">${i + 1}</div>
              <div style="flex:1">
                <div style="font-size:.875rem;font-weight:600">${m.full_name}</div>
                <div style="font-size:.75rem;color:var(--text-muted)">${m.phone}</div>
              </div>
              <div style="text-align:right">
                <div class="tier-badge tier-${m.tier}">${m.tier.toUpperCase()}</div>
                <div style="font-size:.8rem;color:var(--gold);margin-top:4px">🪙 ${m.lifetime_points.toLocaleString('vi-VN')}</div>
              </div>
            </div>`).join('')
          : '<p style="color:var(--text-muted);text-align:center;padding:20px">Chưa có thành viên</p>';
      } catch (e) { console.error(e); }
    }

    async function loadConfig() {
      try {
        const cfg = await api.get('/loyalty/config');
        document.getElementById('cfg-spend').value = cfg.spend_per_point;
        document.getElementById('cfg-birthday').value = cfg.birthday_bonus_points;
        document.getElementById('cfg-silver').value = cfg.silver_threshold;
        document.getElementById('cfg-gold').value = cfg.gold_threshold;
        document.getElementById('cfg-vip').value = cfg.vip_threshold;
      } catch (e) { console.error(e); }
    }

    async function saveConfig() {
      try {
        await api.put('/loyalty/config', {
          spend_per_point: parseFloat(document.getElementById('cfg-spend').value),
          birthday_bonus_points: parseInt(document.getElementById('cfg-birthday').value),
          silver_threshold: parseInt(document.getElementById('cfg-silver').value),
          gold_threshold: parseInt(document.getElementById('cfg-gold').value),
          vip_threshold: parseInt(document.getElementById('cfg-vip').value),
        });
        showToast('✅ Đã lưu cấu hình thành công!', 'success');
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    async function loadRewards() {
      try {
        const rewards = await api.get('/loyalty/rewards/all');
        const tierLabel = { bronze: '🥉 Bronze', silver: '🥈 Silver', gold: '🥇 Gold', vip: '💎 VIP' };
        const typeLabel = { voucher: '🎟️ Voucher', free_item: '🍽️ Món miễn phí', discount: '% Giảm giá' };
        document.getElementById('reward-list').innerHTML = rewards.length
          ? rewards.map(r => `
            <div class="reward-card${r.is_active ? '' : ';opacity:0.5'}">
              <div class="reward-emoji">${r.image_url || '🎁'}</div>
              <h4>${r.name}</h4>
              <p style="font-size:.8rem;color:var(--text-muted);margin:6px 0">${r.description || ''}</p>
              <div class="reward-points">🪙 ${r.points_required.toLocaleString('vi-VN')} điểm</div>
              <div style="display:flex;flex-wrap:wrap;gap:6px;margin:10px 0">
                <span class="badge badge-pending">${typeLabel[r.reward_type] || r.reward_type}</span>
                <span class="tier-badge tier-${r.min_tier}">${r.min_tier.toUpperCase()}+</span>
                <span class="badge ${r.is_active ? 'badge-served' : 'badge-cancelled'}">${r.is_active ? '✅ Đang mở' : '❌ Tắt'}</span>
              </div>
              <div style="font-size:.8rem;color:var(--text-muted)">Còn: ${r.stock === -1 ? '∞' : r.stock}</div>
              <div style="display:flex;gap:8px;margin-top:12px">
                <button class="btn btn-outline btn-sm" onclick="openRewardModal(${JSON.stringify(r).replace(/"/g, "'")})">✏️ Sửa</button>
                <button class="btn btn-outline btn-sm" style="color:var(--accent-red);border-color:rgba(255,107,107,.3)" onclick="deleteReward(${r.id})">🗑️ Xoá</button>
              </div>
            </div>`).join('')
          : '<p style="color:var(--text-muted)">Chưa có phần thưởng</p>';
      } catch (e) { console.error(e); }
    }

    function openRewardModal(r = null) {
      editingRewardId = r ? r.id : null;
      document.getElementById('reward-modal-title').textContent = r ? '✏️ Sửa phần thưởng' : '🎁 Thêm phần thưởng';
      document.getElementById('rw-name').value = r ? r.name : '';
      document.getElementById('rw-desc').value = r ? (r.description || '') : '';
      document.getElementById('rw-emoji').value = r ? (r.image_url || '🎁') : '🎁';
      document.getElementById('rw-points').value = r ? r.points_required : '';
      document.getElementById('rw-type').value = r ? r.reward_type : 'voucher';
      document.getElementById('rw-value').value = r ? r.reward_value : '';
      document.getElementById('rw-tier').value = r ? r.min_tier : 'bronze';
      document.getElementById('rw-stock').value = r ? r.stock : -1;
      document.getElementById('reward-modal').style.display = 'flex';
    }

    function closeRewardModal(e) {
      if (!e || e.target === document.getElementById('reward-modal'))
        document.getElementById('reward-modal').style.display = 'none';
    }

    async function saveReward() {
      const data = {
        name: document.getElementById('rw-name').value.trim(),
        description: document.getElementById('rw-desc').value.trim(),
        image_url: document.getElementById('rw-emoji').value.trim() || '🎁',
        points_required: parseInt(document.getElementById('rw-points').value),
        reward_type: document.getElementById('rw-type').value,
        reward_value: parseFloat(document.getElementById('rw-value').value) || 0,
        min_tier: document.getElementById('rw-tier').value,
        stock: parseInt(document.getElementById('rw-stock').value),
      };
      if (!data.name || !data.points_required) { showToast('Vui lòng điền đủ thông tin', 'error'); return; }
      try {
        if (editingRewardId) {
          await api.put(`/loyalty/rewards/${editingRewardId}`, data);
          showToast('✅ Đã cập nhật phần thưởng', 'success');
        } else {
          await api.post('/loyalty/rewards', data);
          showToast('✅ Đã thêm phần thưởng mới', 'success');
        }
        document.getElementById('reward-modal').style.display = 'none';
        loadRewards();
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    async function deleteReward(id) {
      if (!confirm('Xoá phần thưởng này?')) return;
      try {
        await api.delete(`/loyalty/rewards/${id}`);
        showToast('✅ Đã xoá', 'success');
        loadRewards();
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    async function loadMembers() {
      try {
        allMembers = await api.get('/loyalty/admin/members');
        renderMemberTable(allMembers);
      } catch (e) { console.error(e); }
    }

    function renderMemberTable(members) {
      document.getElementById('member-table-body').innerHTML = members.length
        ? members.map(m => `
          <tr>
            <td><strong>${m.full_name}</strong></td>
            <td style="color:var(--text-muted)">${m.phone}</td>
            <td><span class="tier-badge tier-${m.tier}">${m.tier.toUpperCase()}</span></td>
            <td style="text-align:right;font-weight:700;color:var(--gold)">🪙 ${m.points_balance.toLocaleString('vi-VN')}</td>
            <td style="text-align:right;color:var(--text-muted)">${m.lifetime_points.toLocaleString('vi-VN')}</td>
            <td style="color:var(--text-muted);font-size:.8rem">${new Date(m.joined_at).toLocaleDateString('vi-VN')}</td>
            <td><button class="btn btn-outline btn-sm" onclick="openDrawer(${m.id})">👁️ Chi tiết</button></td>
          </tr>`).join('')
        : '<tr><td colspan="7" style="text-align:center;padding:40px;color:var(--text-muted)">Chưa có thành viên nào</td></tr>';
    }

    function filterMembers() {
      const q = document.getElementById('member-search').value.toLowerCase();
      renderMemberTable(allMembers.filter(m =>
        m.full_name.toLowerCase().includes(q) || m.phone.includes(q)
      ));
    }

    async function openDrawer(memberId) {
      document.getElementById('member-drawer').classList.add('open');
      try {
        const data = await api.get(`/loyalty/admin/members/${memberId}/transactions`);
        const m = data.member;
        document.getElementById('drawer-member-info').innerHTML = `
          <div class="glass" style="padding:16px">
            <div style="display:flex;align-items:center;gap:12px">
              <div style="font-size:2rem">👤</div>
              <div>
                <div style="font-weight:700;font-size:1.1rem">${m.full_name}</div>
                <div style="color:var(--text-muted)">${m.phone}</div>
              </div>
              <div style="margin-left:auto;text-align:right">
                <span class="tier-badge tier-${m.tier}">${m.tier.toUpperCase()}</span>
                <div style="color:var(--gold);font-weight:700;margin-top:4px">🪙 ${m.points_balance.toLocaleString('vi-VN')} điểm</div>
              </div>
            </div>
          </div>`;

        // Admin controls
        document.getElementById('drawer-admin-controls').innerHTML = `
          <h4 style="margin-bottom:12px;font-size:0.9rem">⚙️ Điều chỉnh thủ công</h4>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn btn-outline btn-sm" onclick="promptAdjustPoints(${memberId})">➕ Cộng/Trừ Điểm</button>
            <button class="btn btn-outline btn-sm" onclick="promptChangeTier(${memberId}, '${m.tier}')">🔄 Đổi Hạng</button>
            <button class="btn btn-outline btn-sm" style="color:var(--accent-red);border-color:rgba(255,107,107,.3)" onclick="promptDeleteMember(${memberId})">🗑️ Xoá Thẻ</button>
          </div>
        `;
        const txTypeMap = { earn: '🌟 Tích điểm', redeem: '🎁 Đổi điểm', bonus: '🎉 Thưởng', expire: '⏳ Hết hạn' };
        document.getElementById('drawer-transactions').innerHTML = data.transactions.length
          ? data.transactions.map(t => `
            <div style="display:flex;align-items:center;gap:12px;padding:12px;border-radius:var(--radius-md);background:rgba(255,255,255,0.03);margin-bottom:8px">
              <div style="flex:1">
                <div style="font-size:.875rem;font-weight:600">${txTypeMap[t.type] || t.type}</div>
                <div style="font-size:.75rem;color:var(--text-muted)">${t.description || ''}</div>
                <div style="font-size:.7rem;color:var(--text-muted);margin-top:2px">${new Date(t.created_at).toLocaleString('vi-VN')}</div>
              </div>
              <div style="font-weight:700;${t.points > 0 ? 'color:var(--accent-green)' : 'color:var(--accent-red)'}">${t.points > 0 ? '+' : ''}${t.points}</div>
            </div>`).join('')
          : '<p style="color:var(--text-muted);text-align:center;padding:20px">Chưa có giao dịch</p>';
      } catch (e) { console.error(e); }
    }

    function closeDrawer() {
      document.getElementById('member-drawer').classList.remove('open');
    }

    async function promptAdjustPoints(memberId) {
      const pts = prompt("Nhập số điểm cần điều chỉnh (Dương = Cộng, Âm = Trừ)\\nVí dụ: 100 hoặc -50");
      if (!pts) return;
      const points = parseInt(pts);
      if (isNaN(points)) { showToast('Vui lòng nhập số hợp lệ', 'error'); return; }

      const reason = prompt("Lý do điều chỉnh:", "Điều chỉnh thủ công bởi Admin");
      try {
        const res = await api.post(`/loyalty/admin/members/${memberId}/adjust-points`, {
          points,
          reason: reason || "Điều chỉnh thủ công bởi Admin"
        });
        showToast(res.message, 'success');
        openDrawer(memberId);
        loadMembers();
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    async function promptChangeTier(memberId, currentTier) {
      const tierMap = { '1': 'bronze', '2': 'silver', '3': 'gold', '4': 'vip' };
      const choice = prompt(`Chọn hạng mới cho khách (Hiện tại: ${currentTier.toUpperCase()}):\n1. Bronze\n2. Silver\n3. Gold\n4. VIP\n\nNhập số từ 1-4:`);
      if (!choice || !tierMap[choice]) return;

      try {
        const res = await api.put(`/loyalty/admin/members/${memberId}/tier`, { tier: tierMap[choice] });
        showToast(res.message, 'success');
        openDrawer(memberId);
        loadMembers();
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    async function promptDeleteMember(memberId) {
      if (!confirm("CẢNH BÁO: Hành động này sẽ xoá toàn bộ lịch sử điểm và cấp bậc của khách hàng. Bạn có chắc chắn không?")) return;
      try {
        const res = await api.delete(`/loyalty/admin/members/${memberId}`);
        showToast(res.message, 'success');
        closeDrawer();
        loadMembers();
      } catch (e) { showToast('Lỗi: ' + e.message, 'error'); }
    }

    loadDashboard();
  </script>
</body>
</html>"""

with codecs.open("d:/restaurant-app/frontend/admin/loyalty.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("Done writing loyalty.html via python!")
