// Authentication handling
class AuthManager {
    constructor() {
        this.init();
    }

    init() {
        // Check if already authenticated
        if (Utils.isAuthenticated()) {
            window.location.href = '/dashboard.html';
            return;
        }

        this.setupEventListeners();
    }

    setupEventListeners() {
        // Login form
        const loginForm = document.getElementById('loginForm');
        if (loginForm) {
            loginForm.addEventListener('submit', (e) => this.handleLogin(e));
        }

        // Register form
        const registerForm = document.getElementById('registerForm');
        if (registerForm) {
            registerForm.addEventListener('submit', (e) => this.handleRegister(e));
        }

        // OTP form
        const otpForm = document.getElementById('otpForm');
        if (otpForm) {
            otpForm.addEventListener('submit', (e) => this.handleOTPVerification(e));
        }

        // Phone number formatting
        const phoneInputs = document.querySelectorAll('input[type="tel"]');
        phoneInputs.forEach(input => {
            input.addEventListener('blur', (e) => {
                e.target.value = Utils.formatPhoneNumber(e.target.value);
            });
        });
    }

    async handleLogin(e) {
        e.preventDefault();
        
        const phone = document.getElementById('phone').value;
        const password = document.getElementById('password').value;

        // Validate inputs
        if (!Utils.isValidKenyanPhone(phone)) {
            Utils.showError('Please enter a valid Kenyan phone number (+254XXXXXXXXX)');
            return;
        }

        Utils.showLoading();

        try {
            const response = await fetch(`${CONFIG.API_BASE_URL}/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    phone_number: phone,
                    password: password
                })
            });

            const data = await response.json();

            if (response.ok) {
                // Store token
                Utils.setToken(data.access_token);
                
                // Redirect to dashboard
                window.location.href = '/dashboard.html';
            } else {
                Utils.showError(data.detail || 'Login failed');
            }
        } catch (error) {
            Utils.showError('Network error. Please try again.');
            console.error('Login error:', error);
        } finally {
            Utils.hideLoading();
        }
    }

    async handleRegister(e) {
        e.preventDefault();
        
        const fullName = document.getElementById('fullName').value;
        const phone = document.getElementById('regPhone').value;
        const password = document.getElementById('regPassword').value;

        // Validate inputs
        if (!Utils.isValidKenyanPhone(phone)) {
            Utils.showError('Please enter a valid Kenyan phone number (+254XXXXXXXXX)');
            return;
        }

        if (password.length < 6) {
            Utils.showError('Password must be at least 6 characters long');
            return;
        }

        Utils.showLoading();

        try {
            const response = await fetch(`${CONFIG.API_BASE_URL}/auth/register`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    full_name: fullName,
                    phone_number: phone,
                    password: password
                })
            });

            const data = await response.json();

            if (response.ok) {
                // Store phone for OTP verification
                sessionStorage.setItem('registration_phone', phone);
                
                // Show OTP form
                this.showOTPForm();
                
                Utils.showSuccess('Registration successful! Please verify your phone number.');
                
                // In development, show OTP in console
                if (data.otp) {
                    console.log('OTP for testing:', data.otp);
                    alert(`OTP for testing: ${data.otp}`);
                }
            } else {
                Utils.showError(data.detail || 'Registration failed');
            }
        } catch (error) {
            Utils.showError('Network error. Please try again.');
            console.error('Registration error:', error);
        } finally {
            Utils.hideLoading();
        }
    }

    async handleOTPVerification(e) {
        e.preventDefault();
        
        const otp = document.getElementById('otpCode').value;
        const phone = sessionStorage.getItem('registration_phone');

        if (!phone) {
            Utils.showError('Session expired. Please register again.');
            this.showLogin();
            return;
        }

        if (otp.length !== 6) {
            Utils.showError('Please enter a valid 6-digit OTP');
            return;
        }

        Utils.showLoading();

        try {
            const response = await fetch(`${CONFIG.API_BASE_URL}/auth/verify-otp`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    phone_number: phone,
                    otp: otp
                })
            });

            const data = await response.json();

            if (response.ok) {
                // Clear session storage
                sessionStorage.removeItem('registration_phone');
                
                // Show success and redirect to login
                Utils.showSuccess('Phone number verified successfully! Please login.');
                
                setTimeout(() => {
                    this.showLogin();
                }, 2000);
            } else {
                Utils.showError(data.detail || 'OTP verification failed');
            }
        } catch (error) {
            Utils.showError('Network error. Please try again.');
            console.error('OTP verification error:', error);
        } finally {
            Utils.hideLoading();
        }
    }

    showLogin() {
        document.getElementById('loginForm').classList.remove('hidden');
        document.getElementById('registerForm').classList.add('hidden');
        document.getElementById('otpForm').classList.add('hidden');
    }

    showRegister() {
        document.getElementById('loginForm').classList.add('hidden');
        document.getElementById('registerForm').classList.remove('hidden');
        document.getElementById('otpForm').classList.add('hidden');
    }

    showOTPForm() {
        document.getElementById('loginForm').classList.add('hidden');
        document.getElementById('registerForm').classList.add('hidden');
        document.getElementById('otpForm').classList.remove('hidden');
    }
}

// Global functions for HTML onclick events
function showLogin() {
    authManager.showLogin();
}

function showRegister() {
    authManager.showRegister();
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.authManager = new AuthManager();
});