// Configuration
// Configuration
const getBaseUrl = () => {
    const host = window.location.hostname;
    const protocol = window.location.protocol;
    // If we're running locally, assume backend is on port 8000 of the same host
    if (host === 'localhost' || host === '127.0.0.1') {
        return `${protocol}//${host}:8000`;
    }
    // Production/Deployed logic could go here
    return `${protocol}//${host}:8000`;
};

const BASE_URL = getBaseUrl();

const CONFIG = {
    API_BASE_URL: `${BASE_URL}/api/v1`,
    STATIC_BASE_URL: BASE_URL,
    APP_BASE_URL: window.location.origin,
    STORAGE_KEYS: {
        TOKEN: 'whatsapp_commerce_token',
        USER: 'whatsapp_commerce_user',
        BUSINESS: 'whatsapp_commerce_business'
    }
};

// Performance monitoring (disabled in production)
const Performance = {
    enabled: window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1',
    timers: new Map(),

    start(label) {
        if (!this.enabled) return;
        this.timers.set(label, performance.now());
    },

    end(label) {
        if (!this.enabled) return;
        const start = this.timers.get(label);
        if (start) {
            const duration = performance.now() - start;
            console.log(`⏱️ ${label}: ${duration.toFixed(2)}ms`);
            this.timers.delete(label);
            return duration;
        }
    },

    measure(label, fn) {
        return async (...args) => {
            this.start(label);
            try {
                const result = await fn(...args);
                this.end(label);
                return result;
            } catch (error) {
                this.end(label);
                throw error;
            }
        };
    }
};

// Utility functions
const Utils = {
    // Image URL utilities
    getImageUrl(imagePath) {
        if (!imagePath) return '/placeholder-product.svg';
        if (imagePath.startsWith('http') || imagePath.startsWith('data:')) {
            return imagePath; // Already a full URL or data URL
        }
        return `${CONFIG.STATIC_BASE_URL}${imagePath}`;
    },
    // Show/hide loading
    showLoading() {
        document.getElementById('loading').classList.remove('hidden');
    },

    hideLoading() {
        document.getElementById('loading').classList.add('hidden');
    },

    // Show error message
    showError(message, containerId = 'errorContainer') {
        const container = document.getElementById(containerId);
        if (container) {
            container.innerHTML = `<div class="error-message">${message}</div>`;
            container.classList.remove('hidden');
        } else {
            alert(message);
        }
    },

    // Show success message
    showSuccess(message, containerId = 'successContainer') {
        const container = document.getElementById(containerId);
        if (container) {
            container.innerHTML = `<div class="success-message">${message}</div>`;
            container.classList.remove('hidden');
        } else {
            alert(message);
        }
    },

    // Format currency
    formatCurrency(amount, currency = 'KES') {
        return `${currency} ${parseFloat(amount).toLocaleString()}`;
    },

    // Format phone number
    formatPhoneNumber(phone) {
        // Ensure Kenyan format
        if (phone.startsWith('0')) {
            return '+254' + phone.substring(1);
        }
        if (phone.startsWith('254')) {
            return '+' + phone;
        }
        if (!phone.startsWith('+254')) {
            return '+254' + phone;
        }
        return phone;
    },

    // Validate phone number
    isValidKenyanPhone(phone) {
        const pattern = /^\+254[0-9]\d{8}$/;
        return pattern.test(phone);
    },

    // Get token from storage
    getToken() {
        return localStorage.getItem(CONFIG.STORAGE_KEYS.TOKEN);
    },

    // Set token in storage
    setToken(token) {
        localStorage.setItem(CONFIG.STORAGE_KEYS.TOKEN, token);
    },

    // Remove token from storage
    removeToken() {
        localStorage.removeItem(CONFIG.STORAGE_KEYS.TOKEN);
        localStorage.removeItem(CONFIG.STORAGE_KEYS.USER);
        localStorage.removeItem(CONFIG.STORAGE_KEYS.BUSINESS);
    },

    // Check if user is authenticated
    isAuthenticated() {
        return !!this.getToken();
    },

    // Redirect to login if not authenticated
    requireAuth() {
        if (!this.isAuthenticated()) {
            window.location.href = '/';
            return false;
        }
        return true;
    },

    // Generate WhatsApp message
    generateWhatsAppMessage(businessName, items, total) {
        let message = `Hi! I'd like to place an order from ${businessName}:\n\n`;

        items.forEach(item => {
            message += `• ${item.name} x${item.quantity} - KES ${item.total}\n`;
        });

        message += `\nTotal: KES ${total}\n\nPlease confirm my order. Thank you!`;

        return encodeURIComponent(message);
    },

    // Open WhatsApp
    openWhatsApp(phoneNumber, message = '') {
        const cleanPhone = phoneNumber.replace(/\D/g, '');
        const url = `https://wa.me/${cleanPhone}${message ? '?text=' + message : ''}`;
        window.open(url, '_blank');
    },

    // Copy to clipboard
    async copyToClipboard(text) {
        try {
            await navigator.clipboard.writeText(text);
            return true;
        } catch (err) {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            return true;
        }
    },

    // Debounce function
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // Format date
    formatDate(dateString) {
        if (!dateString) return 'N/A';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-KE', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    // Get URL parameter
    getUrlParameter(name) {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get(name);
    },

    // Set page title
    setPageTitle(title) {
        document.title = `${title} - WhatsApp Commerce`;
    }
};