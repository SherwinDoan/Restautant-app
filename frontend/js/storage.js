/**
 * Storage abstraction layer
 * Switch between localStorage (persistent) and sessionStorage (tab-specific)
 * Default: sessionStorage (để mỗi tab có session riêng)
 */

// Config: Change this to 'localStorage' if you want persistent login across tabs
const STORAGE_MODE = 'sessionStorage'; // 'sessionStorage' or 'localStorage'

const storage = {
  get: (key) => {
    if (STORAGE_MODE === 'sessionStorage') {
      return sessionStorage.getItem(key);
    } else {
      return localStorage.getItem(key);
    }
  },

  set: (key, value) => {
    if (STORAGE_MODE === 'sessionStorage') {
      sessionStorage.setItem(key, value);
    } else {
      localStorage.setItem(key, value);
    }
  },

  remove: (key) => {
    if (STORAGE_MODE === 'sessionStorage') {
      sessionStorage.removeItem(key);
    } else {
      localStorage.removeItem(key);
    }
  },

  clear: () => {
    if (STORAGE_MODE === 'sessionStorage') {
      sessionStorage.clear();
    } else {
      localStorage.clear();
    }
  },

  getAll: () => {
    const store = STORAGE_MODE === 'sessionStorage' ? sessionStorage : localStorage;
    const result = {};
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i);
      result[key] = store.getItem(key);
    }
    return result;
  }
};

// For backward compatibility, also add localStorage.clear() helpers
function clearAllAuthTokens() {
  storage.remove('admin_token');
  storage.remove('admin_name');
  storage.remove('staff_token');
  storage.remove('staff_name');
  storage.remove('staff_emp_id');
  storage.remove('customer_token');
  storage.remove('customer_name');
  storage.remove('customer_phone');
}
