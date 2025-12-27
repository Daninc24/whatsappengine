// API communication layer with performance optimizations
class APIClient {
    constructor() {
        this.baseURL = CONFIG.API_BASE_URL;
        this.cache = new Map();
        this.cacheTimeout = 30 * 1000; // 30 seconds for development
        this.staticCacheTimeout = 5 * 60 * 1000; // 5 minutes for static data
        this.requestQueue = new Map();
    }

    // Enhanced cache with different timeouts for different data types
    setCache(key, data, isStatic = false) {
        this.cache.set(key, {
            data,
            timestamp: Date.now(),
            timeout: isStatic ? this.staticCacheTimeout : this.cacheTimeout
        });
    }

    getCache(key) {
        const cached = this.cache.get(key);
        if (cached && (Date.now() - cached.timestamp) < cached.timeout) {
            return cached.data;
        }
        this.cache.delete(key);
        return null;
    }

    // Get authorization headers
    getAuthHeaders() {
        const token = Utils.getToken();
        return {
            'Content-Type': 'application/json',
            ...(token && { 'Authorization': `Bearer ${token}` })
        };
    }

    // Cache management
    getCacheKey(endpoint, options = {}) {
        return `${endpoint}_${JSON.stringify(options)}`;
    }

    setCache(key, data) {
        this.cache.set(key, {
            data,
            timestamp: Date.now()
        });
    }

    getCache(key) {
        const cached = this.cache.get(key);
        if (cached && (Date.now() - cached.timestamp) < this.cacheTimeout) {
            return cached.data;
        }
        this.cache.delete(key);
        return null;
    }

    clearCache(pattern = null) {
        if (pattern) {
            for (const key of this.cache.keys()) {
                if (key.includes(pattern)) {
                    this.cache.delete(key);
                }
            }
        } else {
            this.cache.clear();
        }
    }

    // Request deduplication
    async deduplicateRequest(key, requestFn) {
        if (this.requestQueue.has(key)) {
            return this.requestQueue.get(key);
        }

        const promise = requestFn();
        this.requestQueue.set(key, promise);

        try {
            const result = await promise;
            this.requestQueue.delete(key);
            return result;
        } catch (error) {
            this.requestQueue.delete(key);
            throw error;
        }
    }

    // Generic API request method with caching
    async request(endpoint, options = {}, useCache = false) {
        const cacheKey = this.getCacheKey(endpoint, options);
        
        // Check cache for GET requests
        if (useCache && (!options.method || options.method === 'GET')) {
            const cached = this.getCache(cacheKey);
            if (cached) {
                return cached;
            }
            
            // Check if same request is already in progress (deduplication)
            if (this.requestQueue.has(cacheKey)) {
                return await this.requestQueue.get(cacheKey);
            }
        }

        const url = `${this.baseURL}${endpoint}`;
        const config = {
            headers: this.getAuthHeaders(),
            ...options
        };

        // Create request promise and store for deduplication
        const requestPromise = this.executeRequest(url, config, cacheKey, useCache, endpoint, options);
        
        if (useCache && (!options.method || options.method === 'GET')) {
            this.requestQueue.set(cacheKey, requestPromise);
        }

        try {
            return await requestPromise;
        } finally {
            this.requestQueue.delete(cacheKey);
        }
    }

    async executeRequest(url, config, cacheKey, useCache, endpoint, options) {
        // Add timeout to prevent hanging requests
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000); // 10 second timeout
        
        try {
            const response = await fetch(url, {
                ...config,
                signal: controller.signal
            });
            
            clearTimeout(timeoutId);
            
            const data = await response.json();

            if (!response.ok) {
                // Handle validation errors (422)
                if (response.status === 422 && data.detail && Array.isArray(data.detail)) {
                    const errorMessages = data.detail.map(err => `${err.loc.join('.')}: ${err.msg}`).join(', ');
                    throw new Error(errorMessages);
                }
                throw new Error(data.detail || `HTTP error! status: ${response.status}`);
            }

            // Cache successful GET requests with appropriate timeout
            if (useCache && (!options.method || options.method === 'GET')) {
                const isStatic = endpoint.includes('/categories') || endpoint.includes('/business');
                this.setCache(cacheKey, data, isStatic);
            }

            // Clear related cache on mutations
            if (options.method && ['POST', 'PUT', 'DELETE'].includes(options.method)) {
                const resource = endpoint.split('/')[1];
                this.clearCache(resource); // Clear cache for the resource
                
                // Clear dashboard cache when products are modified (affects product statistics)
                if (resource === 'products') {
                    this.clearCache('merchants'); // Dashboard endpoint is /merchants/dashboard
                }
            }

            return data;
        } catch (error) {
            clearTimeout(timeoutId);
            
            if (error.name === 'AbortError') {
                throw new Error('Request timeout - please check your connection');
            }
            throw error;
        }
    }

    // Authentication methods
    async login(phoneNumber, password) {
        return this.request('/auth/login', {
            method: 'POST',
            body: JSON.stringify({
                phone_number: phoneNumber,
                password: password
            })
        });
    }

    async register(userData) {
        return this.request('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    }

    async verifyOTP(phoneNumber, otp) {
        return this.request('/auth/verify-otp', {
            method: 'POST',
            body: JSON.stringify({
                phone_number: phoneNumber,
                otp: otp
            })
        });
    }

    async getCurrentUser() {
        return this.request('/auth/me');
    }

    // Business methods
    async createBusiness(businessData) {
        return this.request('/merchants/business', {
            method: 'POST',
            body: JSON.stringify(businessData)
        });
    }

    async getBusiness() {
        return this.request('/merchants/business', {}, true); // Enable caching
    }

    async updateBusiness(businessData) {
        return this.request('/merchants/business', {
            method: 'PUT',
            body: JSON.stringify(businessData)
        });
    }

    async getDashboardData() {
        return this.request('/merchants/dashboard', {}, true); // Enable caching
    }

    // Product methods with caching and image upload
    async createProduct(productData) {
        return this.request('/products/', {
            method: 'POST',
            body: JSON.stringify(productData)
        });
    }

    async uploadProductImage(file, onProgress = null) {
        const formData = new FormData();
        formData.append('image', file);

        const xhr = new XMLHttpRequest();
        
        return new Promise((resolve, reject) => {
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable && onProgress) {
                    const percentComplete = (e.loaded / e.total) * 100;
                    onProgress(percentComplete);
                }
            });

            xhr.addEventListener('load', () => {
                if (xhr.status === 200) {
                    try {
                        const response = JSON.parse(xhr.responseText);
                        resolve(response);
                    } catch (error) {
                        reject(new Error('Invalid response format'));
                    }
                } else {
                    reject(new Error(`Upload failed: ${xhr.status}`));
                }
            });

            xhr.addEventListener('error', (e) => {
                reject(new Error('Upload failed'));
            });

            const uploadUrl = `${this.baseURL}/products/upload-image`;
            
            // IMPORTANT: Must call open() BEFORE setting headers
            xhr.open('POST', uploadUrl);

            const token = Utils.getToken();
            if (token) {
                xhr.setRequestHeader('Authorization', `Bearer ${token}`);
            }

            xhr.send(formData);
        });
    }

    async getProducts(filters = {}) {
        const params = new URLSearchParams();
        Object.keys(filters).forEach(key => {
            if (filters[key] !== null && filters[key] !== undefined && filters[key] !== '') {
                params.append(key, filters[key]);
            }
        });
        
        const queryString = params.toString();
        const endpoint = `/products/${queryString ? '?' + queryString : ''}`;
        
        // Use cache for product listings
        return this.deduplicateRequest(endpoint, () => 
            this.request(endpoint, {}, true)
        );
    }

    async getProduct(productId) {
        return this.request(`/products/${productId}`);
    }

    async updateProduct(productId, productData) {
        return this.request(`/products/${productId}`, {
            method: 'PUT',
            body: JSON.stringify(productData)
        });
    }

    async deleteProduct(productId) {
        return this.request(`/products/${productId}`, {
            method: 'DELETE'
        });
    }

    async bulkUpdateProducts(productIds, updates) {
        return this.request('/products/bulk-update', {
            method: 'POST',
            body: JSON.stringify({
                product_ids: productIds,
                updates: updates
            })
        });
    }

    async bulkDeleteProducts(productIds) {
        return this.request('/products/bulk-delete', {
            method: 'POST',
            body: JSON.stringify(productIds)
        });
    }

    async duplicateProduct(productId) {
        return this.request(`/products/${productId}/duplicate`, {
            method: 'POST'
        });
    }

    async getProductAnalytics(days = 30) {
        return this.request(`/products/analytics?days=${days}`);
    }

    async getProductCategories() {
        return this.request('/products/categories', {}, true); // Use cache
    }

    // Order methods
    async createOrder(orderData, businessId) {
        return this.request(`/orders/?business_id=${businessId}`, {
            method: 'POST',
            body: JSON.stringify(orderData)
        });
    }

    async getOrders(statusFilter = '') {
        const query = statusFilter ? `?status_filter=${statusFilter}` : '';
        return this.request(`/orders/${query}`, {}, true); // Enable caching
    }

    async getOrder(orderId) {
        return this.request(`/orders/${orderId}`);
    }

    async updateOrderStatus(orderId, newStatus) {
        return this.request(`/orders/${orderId}/status`, {
            method: 'PUT',
            body: JSON.stringify({ new_status: newStatus })
        });
    }

    // Payment methods
    async initiateMpesaPayment(paymentData) {
        return this.request('/payments/mpesa/stk-push', {
            method: 'POST',
            body: JSON.stringify(paymentData)
        });
    }

    async initiateCardPayment(paymentData) {
        return this.request('/payments/card', {
            method: 'POST',
            body: JSON.stringify(paymentData)
        });
    }

    async getPaymentStatus(paymentId) {
        return this.request(`/payments/${paymentId}/status`);
    }

    async confirmPayment(transactionId) {
        return this.request(`/payments/confirm/${transactionId}`, {
            method: 'POST'
        });
    }

    // Customer methods
    async getCustomers() {
        return this.request('/customers/');
    }

    async getCustomer(customerId) {
        return this.request(`/customers/${customerId}`);
    }

    async updateCustomerNotes(customerId, notes) {
        return this.request(`/customers/${customerId}/notes`, {
            method: 'PUT',
            body: JSON.stringify({ notes: notes })
        });
    }

    async getCustomerStats() {
        return this.request('/customers/stats/overview');
    }

    async generateInvoice(orderId) {
        return this.request(`/payments/invoice/${orderId}`);
    }

    // Public store methods (no auth required)
    async getPublicStore(storeSlug) {
        return fetch(`${this.baseURL}/store/${storeSlug}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            });
    }
}

// Create global API client instance
window.api = new APIClient();