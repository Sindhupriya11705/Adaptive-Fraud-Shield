/**
 * Adaptive FraudShield - Main Application JavaScript
 * Handles: Theme toggle, OTP flow, sidebar, notifications, WebSocket
 */

// ============ Theme Toggle (Dark/Light Mode) ============
function initTheme() {
    const saved = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeIcon(saved);
}

function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('theme', next);
    updateThemeIcon(next);
}

function updateThemeIcon(theme) {
    const icon = document.querySelector('#themeToggle i');
    if (icon) {
        icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    }
}

// ============ Sidebar Toggle ============
function initSidebar() {
    const toggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');

    if (toggle && sidebar) {
        toggle.addEventListener('click', () => {
            sidebar.classList.toggle('active');
        });

        // Close sidebar on click outside (mobile)
        document.addEventListener('click', (e) => {
            if (window.innerWidth < 992 && sidebar.classList.contains('active')) {
                if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
                    sidebar.classList.remove('active');
                }
            }
        });
    }
}

// ============ OTP Flow ============
let otpTimerInterval = null;

function startOtpTimer(seconds) {
    clearInterval(otpTimerInterval);
    let remaining = seconds;

    const timerEl = document.getElementById('otpTimer');
    if (!timerEl) return;

    otpTimerInterval = setInterval(() => {
        remaining--;
        const min = Math.floor(remaining / 60);
        const sec = remaining % 60;
        timerEl.textContent = `${min}:${sec.toString().padStart(2, '0')}`;

        if (remaining <= 0) {
            clearInterval(otpTimerInterval);
            timerEl.textContent = 'Expired';
            timerEl.classList.add('text-danger');
        }
    }, 1000);
}

function initOtpInputs() {
    const inputs = document.querySelectorAll('.otp-input');
    inputs.forEach((input, idx) => {
        input.addEventListener('input', (e) => {
            const val = e.target.value;
            if (val && idx < inputs.length - 1) {
                inputs[idx + 1].focus();
            }
        });

        input.addEventListener('keydown', (e) => {
            if (e.key === 'Backspace' && !input.value && idx > 0) {
                inputs[idx - 1].focus();
            }
        });

        // Allow paste
        input.addEventListener('paste', (e) => {
            e.preventDefault();
            const pasted = (e.clipboardData || window.clipboardData).getData('text').trim();
            if (/^\d{6}$/.test(pasted)) {
                inputs.forEach((inp, i) => {
                    inp.value = pasted[i] || '';
                });
                inputs[5].focus();
            }
        });
    });
}

function getOtpCode() {
    const inputs = document.querySelectorAll('.otp-input');
    return Array.from(inputs).map(i => i.value).join('');
}

function clearOtpInputs() {
    const inputs = document.querySelectorAll('.otp-input');
    inputs.forEach(i => { i.value = ''; });
    if (inputs.length > 0) inputs[0].focus();
}

function initOtpButtons() {
    const verifyBtn = document.getElementById('verifyOtpBtn');
    const resendBtn = document.getElementById('resendOtpBtn');
    const cancelBtn = document.getElementById('cancelOtpBtn');

    if (verifyBtn) {
        verifyBtn.addEventListener('click', async () => {
            const otp = getOtpCode();
            if (otp.length !== 6) {
                showOtpError('Please enter a 6-digit OTP');
                return;
            }

            const txnId = document.getElementById('otpTransactionId').value;
            verifyBtn.disabled = true;
            verifyBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Verifying...';

            try {
                const csrfToken = document.querySelector('[name=csrf_token]')?.value ||
                    document.querySelector('meta[name=csrf-token]')?.content || '';

                const resp = await fetch('/customer/verify-otp', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({ transaction_id: txnId, otp_code: otp })
                });
                const result = await resp.json();

                if (result.status === 'approved') {
                    clearInterval(otpTimerInterval);
                    bootstrap.Modal.getInstance(document.getElementById('otpModal')).hide();
                    showToast('Transaction Approved', result.message, 'success');
                    setTimeout(() => location.reload(), 1500);
                } else {
                    showOtpError(result.message);
                    clearOtpInputs();
                }
            } catch (err) {
                showOtpError('Network error. Please try again.');
            }

            verifyBtn.disabled = false;
            verifyBtn.innerHTML = '<i class="bi bi-check-lg"></i> Verify OTP';
        });
    }

    if (resendBtn) {
        resendBtn.addEventListener('click', async () => {
            const txnId = document.getElementById('otpTransactionId').value;
            const csrfToken = document.querySelector('[name=csrf_token]')?.value || '';

            try {
                const resp = await fetch('/customer/resend-otp', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({ transaction_id: txnId })
                });
                const result = await resp.json();

                if (result.status === 'success') {
                    document.getElementById('otpHintText').textContent = 'Demo OTP: ' + (result.otp_hint || '');
                    startOtpTimer(result.expires_in || 300);
                    clearOtpInputs();
                    showOtpError('');
                    showToast('OTP Resent', 'New OTP sent to your device', 'info');
                }
            } catch (err) {
                showOtpError('Failed to resend OTP');
            }
        });
    }

    if (cancelBtn) {
        cancelBtn.addEventListener('click', async () => {
            const txnId = document.getElementById('otpTransactionId').value;
            const csrfToken = document.querySelector('[name=csrf_token]')?.value || '';

            try {
                await fetch('/customer/cancel-transaction', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({ transaction_id: txnId })
                });
            } catch (err) { /* ignore */ }

            clearInterval(otpTimerInterval);
            bootstrap.Modal.getInstance(document.getElementById('otpModal')).hide();
            showToast('Transaction Cancelled', 'The transaction has been cancelled.', 'warning');
        });
    }
}

function showOtpError(msg) {
    const el = document.getElementById('otpError');
    if (el) {
        el.textContent = msg;
        el.style.display = msg ? 'block' : 'none';
    }
}

// ============ Toast Notifications ============
function showToast(title, message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = {
        success: 'check-circle-fill',
        danger: 'exclamation-triangle-fill',
        warning: 'exclamation-circle-fill',
        info: 'info-circle-fill'
    };

    const id = 'toast-' + Date.now();
    const html = `
        <div id="${id}" class="toast show" role="alert">
            <div class="toast-header bg-${type} text-white">
                <i class="bi bi-${icons[type] || 'info-circle'} me-2"></i>
                <strong class="me-auto">${title}</strong>
                <small>Now</small>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">${message}</div>
        </div>`;

    container.insertAdjacentHTML('beforeend', html);

    // Auto-remove after 5 seconds
    setTimeout(() => {
        const el = document.getElementById(id);
        if (el) el.remove();
    }, 5000);
}

// ============ Browser Notifications ============
function requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

function showBrowserNotification(title, body) {
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(title, {
            body: body,
            icon: '/static/img/logo.png',
            badge: '/static/img/logo.png'
        });
    }
}

// ============ WebSocket Connection ============
function initWebSocket() {
    if (typeof io === 'undefined') return;

    const socket = io();

    socket.on('connect', () => {
        console.log('WebSocket connected');

        // Join appropriate room
        const userRole = document.querySelector('.user-role');
        if (userRole) {
            const role = userRole.textContent.trim().toLowerCase();
            if (role === 'admin' || role === 'analyst') {
                socket.emit('join_admin');
            }
        }

        // Join user room for personal alerts
        const userId = document.querySelector('[data-user-id]');
        if (userId) {
            socket.emit('join_user', { user_id: userId.dataset.userId });
        }
    });

    // Handle new alerts
    socket.on('new_alert', (alert) => {
        showToast(alert.title, alert.message,
            alert.severity === 'critical' ? 'danger' :
            alert.severity === 'high' ? 'warning' : 'info'
        );

        showBrowserNotification(alert.title, alert.message);

        // Update badge
        const badge = document.getElementById('alertBadge');
        if (badge) {
            const count = parseInt(badge.textContent || '0') + 1;
            badge.textContent = count;
            badge.style.display = 'inline-block';
        }

        const notifDot = document.getElementById('notifDot');
        if (notifDot) notifDot.style.display = 'block';
    });

    socket.on('admin_alert', (alert) => {
        // Add to live alerts list if on admin dashboard
        const list = document.getElementById('liveAlertsList');
        if (list) {
            const sevClass = alert.severity === 'critical' ? 'danger' :
                             alert.severity === 'high' ? 'warning' : 'info';
            const html = `
                <div class="list-group-item border-0 border-bottom py-2 px-3 fade-in">
                    <div class="d-flex align-items-center">
                        <i class="bi bi-exclamation-triangle-fill text-${sevClass} me-2"></i>
                        <div class="flex-grow-1">
                            <div class="fw-semibold small">${alert.title}</div>
                            <small class="text-muted">${new Date().toLocaleTimeString()}</small>
                        </div>
                        <span class="badge bg-${sevClass}">${alert.severity}</span>
                    </div>
                </div>`;
            list.insertAdjacentHTML('afterbegin', html);
        }
    });
}

// ============ Initialize ============
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initOtpInputs();
    initOtpButtons();
    initWebSocket();
    requestNotificationPermission();

    // Theme toggle button
    const themeBtn = document.getElementById('themeToggle');
    if (themeBtn) {
        themeBtn.addEventListener('click', toggleTheme);
    }

    // Auto-dismiss alerts
    document.querySelectorAll('.alert-dismissible').forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });
});
