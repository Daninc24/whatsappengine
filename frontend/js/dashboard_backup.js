// Dashboard functionality
class Dashboard {
    constructor() {
        this.currentSection = 'overview';
        this.business = null;
        this.products = [];
        this.filteredProducts = [];
        this.orders = [];
        this.editingProduct = null;
        this.selectedProducts = [];
        this.currentFilters = {
            page: 1,
            limit: 20,
            search: '',
            category: '',
            stock: '',
            featured: '',
            sort_by: 'created_at',
            sort_order: 'desc'
        };
        this.pagination = null;
        
        this.init();
    }

    async init() {
        // Check authentication
        if (!Utils.requireAuth()) return;

        // Setup event listeners
        this.setupEventListeners();

        // Load initial data
        await this.loadDashboardData();
        
        Utils.hideLoading();
    }

    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                this.switchSection(e.target.dataset.section);
            });
        });

        // Logout
        const logoutBtn = document.getElementById('logoutBtn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', () => {
                this.logout();
            });
        }

        // Share store
        const shareStoreBtn = document.getElementById('shareStoreBtn');
        if (shareStoreBtn) {
            shareStoreBtn.addEventListener('click', () => {
                this.shareStore();
            });
        }

        // Setup dashboard-specific event listeners
        this.setupDashboardEventListeners();

        // Modal close buttons
        document.querySelectorAll('.modal-close').forEach(btn => {
            btn.addEventListener('click', () => {
                this.closeModals();
            });
        });
    }

    async loadDashboardData() {
        try {
            Utils.showLoading();

            // Try to load business data
            try {
                this.business = await api.getBusiness();
                
                // Business exists, load full dashboard
                await this.loadFullDashboard();
                
            } catch (error) {
                if (error.message.includes('Business not found')) {
                    // No business exists, show onboarding
                    this.showBusinessOnboarding();
                    return;
                } else {
                    throw error; // Re-throw other errors
                }
            }

        } catch (error) {
            Utils.showError('Failed to load dashboard data: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async loadFullDashboard() {
        try {
            // Load dashboard stats
            const dashboardData = await api.getDashboardData();
            
            // Load products with initial filters
            await this.loadProducts();
            
            // Load orders
            this.orders = await api.getOrders();

            // Load product categories for filters
            await this.loadProductCategories();

            // Update UI
            this.updateOverviewSection(dashboardData);
            this.updateProductsSection();
            this.updateOrdersSection();
            this.updateSettingsSection();
            
            // Show welcome message for new businesses
            if (this.products.length === 0) {
                this.showWelcomeGuide();
            }
            
        } catch (error) {
            Utils.showError('Failed to load dashboard data: ' + error.message);
        }
    }

    async loadProductCategories() {
        try {
            const categories = await api.getProductCategories();
            const categoryFilter = document.getElementById('categoryFilter');
            
            if (categoryFilter) {
                // Clear existing options except "All Categories"
                categoryFilter.innerHTML = '<option value="">All Categories</option>';
                
                // Add category options
                categories.forEach(category => {
                    const option = document.createElement('option');
                    option.value = category.name;
                    option.textContent = `${category.name} (${category.count})`;
                    categoryFilter.appendChild(option);
                });
            }
        } catch (error) {
            console.error('Failed to load categories:', error);
        }
    }

    showBusinessOnboarding() {
        // Hide all sections
        document.querySelectorAll('.section').forEach(section => {
            section.classList.remove('active');
        });
        
        // Show advanced onboarding
        const onboardingHTML = `
            <div class="onboarding-container">
                <div class="onboarding-header">
                    <h1>🚀 Welcome to WhatsApp Commerce!</h1>
                    <p>Let's set up your business in just a few steps and get you selling in minutes.</p>
                    <div class="progress-bar">
                        <div class="progress-step active" data-step="1">
                            <div class="step-number">1</div>
                            <span>Business Info</span>
                        </div>
                        <div class="progress-step" data-step="2">
                            <div class="step-number">2</div>
                            <span>Store Setup</span>
                        </div>
                        <div class="progress-step" data-step="3">
                            <div class="step-number">3</div>
                            <span>First Product</span>
                        </div>
                        <div class="progress-step" data-step="4">
                            <div class="step-number">4</div>
                            <span>Go Live!</span>
                        </div>
                    </div>
                </div>

                <!-- Step 1: Business Information -->
                <div class="onboarding-step active" id="step1">
                    <div class="step-content">
                        <h2>📋 Tell us about your business</h2>
                        <p>This information will be displayed on your store and invoices.</p>
                        
                        <form id="businessOnboardingForm" class="onboarding-form">
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="businessName">Business Name *</label>
                                    <input type="text" id="businessName" placeholder="e.g., John's Electronics" required>
                                    <small>This will be your store name</small>
                                </div>
                                
                                <div class="form-group">
                                    <label for="businessCategory">Category</label>
                                    <select id="businessCategory">
                                        <option value="">Select category</option>
                                        <option value="electronics">Electronics</option>
                                        <option value="fashion">Fashion & Clothing</option>
                                        <option value="food">Food & Beverages</option>
                                        <option value="beauty">Beauty & Personal Care</option>
                                        <option value="home">Home & Garden</option>
                                        <option value="sports">Sports & Fitness</option>
                                        <option value="books">Books & Education</option>
                                        <option value="automotive">Automotive</option>
                                        <option value="services">Services</option>
                                        <option value="other">Other</option>
                                    </select>
                                </div>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="whatsappNumber">WhatsApp Business Number *</label>
                                    <input type="tel" id="whatsappNumber" placeholder="+254712345678" required>
                                    <small>Customers will contact you on this number</small>
                                </div>
                                
                                <div class="form-group">
                                    <label for="businessLocation">Location *</label>
                                    <input type="text" id="businessLocation" placeholder="e.g., Nairobi, Kenya" required>
                                    <small>Where is your business located?</small>
                                </div>
                            </div>
                            
                            <div class="form-group">
                                <label for="businessDescription">Business Description</label>
                                <textarea id="businessDescription" rows="3" placeholder="Tell customers about your business, what makes you special..."></textarea>
                                <small>This helps customers understand what you offer</small>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="currency">Currency</label>
                                    <select id="currency">
                                        <option value="KES">KES - Kenyan Shilling</option>
                                        <option value="USD">USD - US Dollar</option>
                                        <option value="EUR">EUR - Euro</option>
                                        <option value="GBP">GBP - British Pound</option>
                                    </select>
                                </div>
                                
                                <div class="form-group">
                                    <label for="businessHours">Business Hours</label>
                                    <input type="text" id="businessHours" placeholder="e.g., Mon-Fri 9AM-6PM">
                                    <small>When are you available?</small>
                                </div>
                            </div>
                        </form>
                        
                        <div class="step-actions">
                            <button type="button" class="btn-primary" onclick="dashboard.nextOnboardingStep()">
                                Continue to Store Setup →
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Step 2: Store Setup -->
                <div class="onboarding-step" id="step2">
                    <div class="step-content">
                        <h2>🏪 Customize your store</h2>
                        <p>Make your store look professional and trustworthy.</p>
                        
                        <div class="store-preview">
                            <div class="preview-header">
                                <h3>Store Preview</h3>
                                <div class="preview-device">📱</div>
                            </div>
                            <div class="preview-content" id="storePreview">
                                <div class="preview-store">
                                    <div class="preview-logo">🏪</div>
                                    <h4 id="previewBusinessName">Your Business Name</h4>
                                    <p id="previewDescription">Your business description will appear here</p>
                                    <div class="preview-contact">
                                        <span>📱 <span id="previewWhatsApp">+254XXXXXXXXX</span></span>
                                        <span>📍 <span id="previewLocation">Your Location</span></span>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="customization-options">
                            <div class="form-group">
                                <label for="storeTheme">Store Theme</label>
                                <div class="theme-options">
                                    <div class="theme-option active" data-theme="green">
                                        <div class="theme-color" style="background: #25D366"></div>
                                        <span>WhatsApp Green</span>
                                    </div>
                                    <div class="theme-option" data-theme="blue">
                                        <div class="theme-color" style="background: #1877F2"></div>
                                        <span>Professional Blue</span>
                                    </div>
                                    <div class="theme-option" data-theme="purple">
                                        <div class="theme-color" style="background: #8B5CF6"></div>
                                        <span>Modern Purple</span>
                                    </div>
                                    <div class="theme-option" data-theme="orange">
                                        <div class="theme-color" style="background: #F97316"></div>
                                        <span>Energetic Orange</span>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="form-group">
                                <label for="welcomeMessage">Welcome Message</label>
                                <textarea id="welcomeMessage" rows="2" placeholder="Welcome to our store! We offer the best products at great prices."></textarea>
                                <small>This message will greet your customers</small>
                            </div>
                        </div>
                        
                        <div class="step-actions">
                            <button type="button" class="btn-secondary" onclick="dashboard.prevOnboardingStep()">
                                ← Back
                            </button>
                            <button type="button" class="btn-primary" onclick="dashboard.nextOnboardingStep()">
                                Continue to Products →
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Step 3: First Product -->
                <div class="onboarding-step" id="step3">
                    <div class="step-content">
                        <h2>📦 Add your first product</h2>
                        <p>Let's add a product to get your store ready for customers.</p>
                        
                        <form id="firstProductForm" class="onboarding-form">
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="productName">Product Name *</label>
                                    <input type="text" id="productName" placeholder="e.g., iPhone 15 Pro" required>
                                </div>
                                
                                <div class="form-group">
                                    <label for="productPrice">Price *</label>
                                    <input type="number" id="productPrice" placeholder="0.00" step="0.01" required>
                                </div>
                            </div>
                            
                            <div class="form-group">
                                <label for="productDescription">Description</label>
                                <textarea id="productDescription" rows="3" placeholder="Describe your product, its features, benefits..."></textarea>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="productStock">Stock Quantity</label>
                                    <input type="number" id="productStock" placeholder="10" min="0">
                                </div>
                                
                                <div class="form-group">
                                    <label for="productCategory">Category</label>
                                    <select id="productCategory">
                                        <option value="">Select category</option>
                                        <option value="electronics">Electronics</option>
                                        <option value="fashion">Fashion</option>
                                        <option value="food">Food & Beverages</option>
                                        <option value="beauty">Beauty</option>
                                        <option value="home">Home & Garden</option>
                                        <option value="sports">Sports</option>
                                        <option value="books">Books</option>
                                        <option value="automotive">Automotive</option>
                                        <option value="other">Other</option>
                                    </select>
                                </div>
                            </div>
                            
                            <div class="form-group">
                                <label for="productImage">Product Image URL (Optional)</label>
                                <input type="url" id="productImage" placeholder="https://example.com/image.jpg">
                                <small>You can add images later. For now, you can use image URLs from the web.</small>
                            </div>
                        </form>
                        
                        <div class="step-actions">
                            <button type="button" class="btn-secondary" onclick="dashboard.prevOnboardingStep()">
                                ← Back
                            </button>
                            <button type="button" class="btn-primary" onclick="dashboard.nextOnboardingStep()">
                                Create Store & Product →
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Step 4: Success -->
                <div class="onboarding-step" id="step4">
                    <div class="step-content success-step">
                        <div class="success-animation">🎉</div>
                        <h2>Congratulations! Your store is live!</h2>
                        <p>You've successfully created your WhatsApp commerce store. Here's what you can do next:</p>
                        
                        <div class="success-actions">
                            <div class="action-card">
                                <div class="action-icon">🔗</div>
                                <h3>Share Your Store</h3>
                                <p>Copy your store link and share it with customers</p>
                                <div class="store-url-container">
                                    <input type="text" id="generatedStoreUrl" readonly>
                                    <button onclick="dashboard.copyStoreUrl()" class="btn-secondary">Copy</button>
                                </div>
                            </div>
                            
                            <div class="action-card">
                                <div class="action-icon">📱</div>
                                <h3>WhatsApp Integration</h3>
                                <p>Customers can order directly via WhatsApp</p>
                                <button onclick="dashboard.testWhatsApp()" class="btn-secondary">Test WhatsApp</button>
                            </div>
                            
                            <div class="action-card">
                                <div class="action-icon">📊</div>
                                <h3>Manage Your Business</h3>
                                <p>Add more products, track orders, and grow your business</p>
                                <button onclick="dashboard.completedOnboarding()" class="btn-primary">Go to Dashboard</button>
                            </div>
                        </div>
                        
                        <div class="next-steps">
                            <h3>🚀 Next Steps to Grow Your Business:</h3>
                            <ul>
                                <li>✅ Add more products to your catalog</li>
                                <li>✅ Set up M-Pesa payments for instant transactions</li>
                                <li>✅ Share your store link on social media</li>
                                <li>✅ Create WhatsApp status updates about your products</li>
                                <li>✅ Use the analytics to track your performance</li>
                            </ul>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Add to main content area
        document.querySelector('.app-main').innerHTML = onboardingHTML;
        
        // Setup onboarding event listeners
        this.setupOnboardingEventListeners();
    }

    async restoreDashboardLayout() {
        // Restore the original dashboard HTML structure
        const dashboardHTML = `
            <!-- Success/Error Messages -->
            <div id="successContainer" class="hidden"></div>
            <div id="errorContainer" class="hidden"></div>
            
            <!-- Overview Section -->
            <section id="overview" class="section active">
                <div class="stats-grid">
                    <div class="stat-card">
                        <h3>Total Revenue</h3>
                        <p class="stat-value" id="totalRevenue">KES 0</p>
                    </div>
                    <div class="stat-card">
                        <h3>Pending Orders</h3>
                        <p class="stat-value" id="pendingOrders">0</p>
                    </div>
                    <div class="stat-card">
                        <h3>Total Products</h3>
                        <p class="stat-value" id="totalProducts">0</p>
                    </div>
                    <div class="stat-card">
                        <h3>Total Customers</h3>
                        <p class="stat-value" id="totalCustomers">0</p>
                    </div>
                </div>

                <div class="recent-orders">
                    <h3>Recent Orders</h3>
                    <div id="recentOrdersList" class="orders-list">
                        <!-- Orders will be loaded here -->
                    </div>
                </div>
            </section>

            <!-- Products Section -->
            <section id="products" class="section">
                <div class="section-header">
                    <h2>Products</h2>
                    <button id="addProductBtn" class="btn-primary">Add Product</button>
                </div>
                <div id="productsList" class="products-grid">
                    <!-- Products will be loaded here -->
                </div>
            </section>

            <!-- Orders Section -->
            <section id="orders" class="section">
                <div class="section-header">
                    <h2>Orders</h2>
                    <select id="orderStatusFilter">
                        <option value="">All Orders</option>
                        <option value="pending">Pending</option>
                        <option value="confirmed">Confirmed</option>
                        <option value="paid">Paid</option>
                        <option value="delivered">Delivered</option>
                    </select>
                </div>
                <div id="ordersList" class="orders-list">
                    <!-- Orders will be loaded here -->
                </div>
            </section>

            <!-- Customers Section -->
            <section id="customers" class="section">
                <h2>Customers</h2>
                <div id="customersList" class="customers-list">
                    <!-- Customers will be loaded here -->
                </div>
            </section>

            <!-- Settings Section -->
            <section id="settings" class="section">
                <h2>Business Settings</h2>
                <form id="businessForm" class="settings-form">
                    <div class="form-group">
                        <label for="businessName">Business Name</label>
                        <input type="text" id="businessName" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="businessLocation">Location</label>
                        <input type="text" id="businessLocation" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="businessDescription">Description</label>
                        <textarea id="businessDescription" rows="3"></textarea>
                    </div>
                    
                    <div class="form-group">
                        <label for="whatsappNumber">WhatsApp Number</label>
                        <input type="tel" id="whatsappNumber" readonly>
                    </div>
                    
                    <div class="form-group">
                        <label for="storeUrl">Store URL</label>
                        <input type="url" id="storeUrl" readonly>
                        <button type="button" id="copyUrlBtn" class="btn-secondary">Copy</button>
                    </div>
                    
                    <button type="submit" class="btn-primary">Update Settings</button>
                </form>
            </section>
        `;
        
        document.querySelector('.app-main').innerHTML = dashboardHTML;
        
        // Re-setup event listeners for the restored elements
        this.setupDashboardEventListeners();
    }

    setupDashboardEventListeners() {
        // Add product button
        const addProductBtn = document.getElementById('addProductBtn');
        if (addProductBtn) {
            addProductBtn.addEventListener('click', () => {
                this.showProductModal();
            });
        }

        // Product form
        const productForm = document.getElementById('productForm');
        if (productForm) {
            productForm.addEventListener('submit', (e) => {
                this.handleProductSubmit(e);
            });
        }

        // Setup image upload functionality
        this.setupImageUpload();

        // Setup debounced search
        this.setupDebouncedSearch();

        // Setup modal tabs
        this.setupModalTabs();

        // Business form
        const businessForm = document.getElementById('businessForm');
        if (businessForm) {
            businessForm.addEventListener('submit', (e) => {
                this.handleBusinessUpdate(e);
            });
        }

        // Order status filter
        const orderStatusFilter = document.getElementById('orderStatusFilter');
        if (orderStatusFilter) {
            orderStatusFilter.addEventListener('change', (e) => {
                this.filterOrders(e.target.value);
            });
        }

        // Copy store URL
        const copyUrlBtn = document.getElementById('copyUrlBtn');
        if (copyUrlBtn) {
            copyUrlBtn.addEventListener('click', () => {
                this.copyStoreUrl();
            });
        }

        // Setup advanced product management listeners
        this.setupAdvancedProductListeners();

        // Duplicate product button in modal
        const duplicateBtn = document.getElementById('duplicateProductBtn');
        if (duplicateBtn) {
            duplicateBtn.addEventListener('click', () => {
                if (this.editingProduct) {
                    this.duplicateProduct(this.editingProduct.id);
                    this.closeModals();
                }
            });
        }

        // Close menus when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.product-actions-menu')) {
                document.querySelectorAll('.product-menu').forEach(menu => {
                    menu.style.display = 'none';
                });
            }
        });
    }

    async handleBusinessCreation(e) {
        e.preventDefault();
        
        const businessData = {
            name: document.getElementById('businessName').value,
            whatsapp_number: document.getElementById('whatsappNumber').value,
            location: document.getElementById('businessLocation').value,
            description: document.getElementById('businessDescription').value,
            currency: document.getElementById('currency').value
        };

        // Validate WhatsApp number
        if (!Utils.isValidKenyanPhone(businessData.whatsapp_number)) {
            Utils.showError('Please enter a valid Kenyan phone number (+254XXXXXXXXX)');
            return;
        }

        try {
            Utils.showLoading();
            
            const result = await api.createBusiness(businessData);
            
            Utils.showSuccess('Business created successfully! 🎉');
            
            // Restore the original dashboard layout
            await this.restoreDashboardLayout();
            
            // Reload dashboard data
            await this.loadDashboardData();
            
            // Switch to overview section
            this.switchSection('overview');
            
        } catch (error) {
            Utils.showError('Failed to create business: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    switchSection(sectionName) {
        // Check if we're in business creation mode
        if (document.querySelector('.business-creation')) {
            // Don't try to switch sections during business creation
            return;
        }
        
        // Update navigation
        const navItems = document.querySelectorAll('.nav-item');
        navItems.forEach(item => {
            item.classList.remove('active');
        });
        
        const targetNavItem = document.querySelector(`[data-section="${sectionName}"]`);
        if (targetNavItem) {
            targetNavItem.classList.add('active');
        }

        // Update sections
        const sections = document.querySelectorAll('.section');
        sections.forEach(section => {
            section.classList.remove('active');
        });
        
        const targetSection = document.getElementById(sectionName);
        if (targetSection) {
            targetSection.classList.add('active');
        }

        this.currentSection = sectionName;

        // Load section-specific data if needed
        if (sectionName === 'orders') {
            this.loadOrders();
        } else if (sectionName === 'customers') {
            this.loadCustomers();
        }
    }

    updateOverviewSection(data) {
        document.getElementById('totalRevenue').textContent = Utils.formatCurrency(data.total_revenue);
        document.getElementById('pendingOrders').textContent = data.order_stats.pending || 0;
        document.getElementById('totalProducts').textContent = this.products.length;
        document.getElementById('totalCustomers').textContent = data.top_customers.length;

        // Update recent orders
        const recentOrdersList = document.getElementById('recentOrdersList');
        recentOrdersList.innerHTML = '';

        data.recent_orders.forEach(order => {
            const orderElement = document.createElement('div');
            orderElement.className = 'order-item';
            orderElement.innerHTML = `
                <div class="order-info">
                    <strong>#${order.order_number}</strong>
                    <p>${order.customer_name}</p>
                    <small>${Utils.formatDate(order.created_at)}</small>
                </div>
                <div class="order-status">
                    <span class="status-badge status-${order.status}">${order.status}</span>
                    <strong>${Utils.formatCurrency(order.total)}</strong>
                </div>
            `;
            recentOrdersList.appendChild(orderElement);
        });
    }

    updateProductsSection() {
        const productsList = document.getElementById('productsList');
        const currentView = document.querySelector('.view-btn.active').dataset.view;
        
        // Update stats
        this.updateProductStats();
        
        // Clear current products
        productsList.innerHTML = '';
        
        if (this.filteredProducts.length === 0) {
            productsList.innerHTML = `
                <div class="no-products">
                    <div class="no-products-icon">📦</div>
                    <h3>No products found</h3>
                    <p>Add your first product to get started</p>
                    <button onclick="dashboard.showProductModal()" class="btn-primary">Add Product</button>
                </div>
            `;
            return;
        }
        
        // Set view class
        productsList.className = `products-container ${currentView}-view`;
        
        this.filteredProducts.forEach(product => {
            const productElement = document.createElement('div');
            productElement.className = `product-item ${currentView === 'grid' ? 'product-card' : 'product-row'}`;
            
            if (currentView === 'grid') {
                productElement.innerHTML = this.renderProductCard(product);
            } else {
                productElement.innerHTML = this.renderProductRow(product);
            }
            
            productsList.appendChild(productElement);
        });
        
        // Update pagination
        this.updatePagination();
    }

    renderProductCard(product) {
        const stockStatus = product.stock_status || 'in_stock';
        const stockClass = stockStatus === 'out_of_stock' ? 'out-of-stock' : 
                          stockStatus === 'low_stock' ? 'low-stock' : 'in-stock';
        
        return `
            <div class="product-image">
                ${product.image_url ? 
                    `<img src="${product.image_url}" alt="${product.name}" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';">
                     <div class="image-placeholder" style="display: none;">📦</div>` : 
                    '<div class="image-placeholder">📦</div>'
                }
                ${product.is_featured ? '<div class="featured-badge">⭐ Featured</div>' : ''}
                ${product.discount_price ? '<div class="discount-badge">Sale</div>' : ''}
            </div>
            <div class="product-info">
                <div class="product-header">
                    <h3 class="product-name">${product.name}</h3>
                    <div class="product-actions-menu">
                        <button class="menu-btn" onclick="dashboard.toggleProductMenu('${product.id}')">⋮</button>
                        <div class="product-menu" id="menu-${product.id}">
                            <button onclick="dashboard.editProduct('${product.id}')">✏️ Edit</button>
                            <button onclick="dashboard.duplicateProduct('${product.id}')">📋 Duplicate</button>
                            <button onclick="dashboard.toggleProductStatus('${product.id}')">
                                ${product.is_active ? '🚫 Deactivate' : '✅ Activate'}
                            </button>
                            <button onclick="dashboard.deleteProduct('${product.id}')" class="danger">🗑️ Delete</button>
                        </div>
                    </div>
                </div>
                
                <div class="product-pricing">
                    ${product.discount_price ? 
                        `<span class="original-price">KES ${product.price}</span>
                         <span class="discount-price">KES ${product.discount_price}</span>` :
                        `<span class="regular-price">KES ${product.price}</span>`
                    }
                </div>
                
                <div class="product-meta">
                    <span class="product-category">${product.category || 'Uncategorized'}</span>
                    <span class="product-sku">SKU: ${product.sku || 'N/A'}</span>
                </div>
                
                <div class="product-stock ${stockClass}">
                    <span class="stock-indicator"></span>
                    <span class="stock-text">
                        ${stockStatus === 'out_of_stock' ? 'Out of Stock' :
                          stockStatus === 'low_stock' ? `Low Stock (${product.stock_quantity})` :
                          `In Stock (${product.stock_quantity})`}
                    </span>
                </div>
                
                <div class="product-stats">
                    <span class="stat">👁️ ${product.views_count || 0}</span>
                    <span class="stat">🛒 ${product.sales_count || 0}</span>
                    ${product.rating ? `<span class="stat">⭐ ${product.rating.toFixed(1)}</span>` : ''}
                </div>
                
                <div class="product-actions">
                    <label class="checkbox-container">
                        <input type="checkbox" class="product-checkbox" value="${product.id}" 
                               onchange="dashboard.updateSelectedProducts()">
                        <span class="checkmark"></span>
                    </label>
                    <button onclick="dashboard.editProduct('${product.id}')" class="btn-secondary">Edit</button>
                </div>
            </div>
        `;
    }

    renderProductRow(product) {
        const stockStatus = product.stock_status || 'in_stock';
        const stockClass = stockStatus === 'out_of_stock' ? 'out-of-stock' : 
                          stockStatus === 'low_stock' ? 'low-stock' : 'in-stock';
        
        return `
            <div class="product-row-content">
                <div class="product-select">
                    <label class="checkbox-container">
                        <input type="checkbox" class="product-checkbox" value="${product.id}" 
                               onchange="dashboard.updateSelectedProducts()">
                        <span class="checkmark"></span>
                    </label>
                </div>
                
                <div class="product-image-small">
                    ${product.image_url ? 
                        `<img src="${product.image_url}" alt="${product.name}">` : 
                        '<div class="image-placeholder-small">📦</div>'
                    }
                </div>
                
                <div class="product-details">
                    <div class="product-name-row">
                        <h4>${product.name}</h4>
                        ${product.is_featured ? '<span class="featured-tag">⭐</span>' : ''}
                        ${!product.is_active ? '<span class="inactive-tag">Inactive</span>' : ''}
                    </div>
                    <div class="product-meta-row">
                        <span class="category">${product.category || 'Uncategorized'}</span>
                        <span class="sku">SKU: ${product.sku || 'N/A'}</span>
                    </div>
                </div>
                
                <div class="product-pricing-col">
                    ${product.discount_price ? 
                        `<div class="price-with-discount">
                            <span class="original-price">KES ${product.price}</span>
                            <span class="discount-price">KES ${product.discount_price}</span>
                         </div>` :
                        `<span class="regular-price">KES ${product.price}</span>`
                    }
                </div>
                
                <div class="product-stock-col ${stockClass}">
                    <div class="stock-info">
                        <span class="stock-number">${product.stock_quantity}</span>
                        <span class="stock-status">${stockStatus.replace('_', ' ')}</span>
                    </div>
                </div>
                
                <div class="product-stats-col">
                    <div class="stats-grid">
                        <span class="stat-item">
                            <span class="stat-value">${product.views_count || 0}</span>
                            <span class="stat-label">Views</span>
                        </span>
                        <span class="stat-item">
                            <span class="stat-value">${product.sales_count || 0}</span>
                            <span class="stat-label">Sales</span>
                        </span>
                    </div>
                </div>
                
                <div class="product-actions-col">
                    <div class="action-buttons">
                        <button onclick="dashboard.editProduct('${product.id}')" class="btn-icon" title="Edit">✏️</button>
                        <button onclick="dashboard.duplicateProduct('${product.id}')" class="btn-icon" title="Duplicate">📋</button>
                        <button onclick="dashboard.toggleProductStatus('${product.id}')" class="btn-icon" title="${product.is_active ? 'Deactivate' : 'Activate'}">
                            ${product.is_active ? '🚫' : '✅'}
                        </button>
                        <button onclick="dashboard.deleteProduct('${product.id}')" class="btn-icon danger" title="Delete">🗑️</button>
                    </div>
                </div>
            </div>
        `;
    }

    updateProductStats() {
        if (!this.products) return;
        
        const totalProducts = this.products.length;
        const activeProducts = this.products.filter(p => p.is_active).length;
        const lowStockProducts = this.products.filter(p => p.stock_status === 'low_stock').length;
        
        document.getElementById('totalProductsCount').textContent = totalProducts;
        document.getElementById('activeProductsCount').textContent = activeProducts;
        document.getElementById('lowStockCount').textContent = lowStockProducts;
    }

    updatePagination() {
        const paginationInfo = document.getElementById('paginationInfo');
        const pageNumbers = document.getElementById('pageNumbers');
        const prevBtn = document.getElementById('prevPageBtn');
        const nextBtn = document.getElementById('nextPageBtn');
        
        if (!this.pagination) return;
        
        const { page, limit, total, pages } = this.pagination;
        const start = (page - 1) * limit + 1;
        const end = Math.min(page * limit, total);
        
        paginationInfo.textContent = `Showing ${start}-${end} of ${total} products`;
        
        // Update buttons
        prevBtn.disabled = page <= 1;
        nextBtn.disabled = page >= pages;
        
        // Update page numbers
        pageNumbers.innerHTML = '';
        const maxPages = 5;
        let startPage = Math.max(1, page - Math.floor(maxPages / 2));
        let endPage = Math.min(pages, startPage + maxPages - 1);
        
        if (endPage - startPage < maxPages - 1) {
            startPage = Math.max(1, endPage - maxPages + 1);
        }
        
        for (let i = startPage; i <= endPage; i++) {
            const pageBtn = document.createElement('button');
            pageBtn.className = `page-btn ${i === page ? 'active' : ''}`;
            pageBtn.textContent = i;
            pageBtn.onclick = () => this.goToPage(i);
            pageNumbers.appendChild(pageBtn);
        }
    }

    updateOrdersSection() {
        const ordersList = document.getElementById('ordersList');
        ordersList.innerHTML = '';

        this.orders.forEach(order => {
            const orderElement = document.createElement('div');
            orderElement.className = 'order-card';
            orderElement.innerHTML = `
                <div class="order-header">
                    <h3>#${order.order_number}</h3>
                    <span class="status-badge status-${order.status}">${order.status}</span>
                </div>
                <div class="order-details">
                    <p><strong>Customer:</strong> ${order.customer_name}</p>
                    <p><strong>Phone:</strong> ${order.customer_phone}</p>
                    <p><strong>Total:</strong> ${Utils.formatCurrency(order.total)}</p>
                    <p><strong>Date:</strong> ${Utils.formatDate(order.created_at)}</p>
                </div>
                <div class="order-items">
                    ${order.items.map(item => `
                        <div class="order-item">
                            ${item.product_name} x${item.quantity} - ${Utils.formatCurrency(item.total)}
                        </div>
                    `).join('')}
                </div>
                <div class="order-actions">
                    <select onchange="dashboard.updateOrderStatus('${order.id}', this.value)">
                        <option value="">Change Status</option>
                        <option value="confirmed" ${order.status === 'confirmed' ? 'selected' : ''}>Confirmed</option>
                        <option value="processing" ${order.status === 'processing' ? 'selected' : ''}>Processing</option>
                        <option value="shipped" ${order.status === 'shipped' ? 'selected' : ''}>Shipped</option>
                        <option value="delivered" ${order.status === 'delivered' ? 'selected' : ''}>Delivered</option>
                        <option value="cancelled" ${order.status === 'cancelled' ? 'selected' : ''}>Cancelled</option>
                    </select>
                </div>
            `;
            ordersList.appendChild(orderElement);
        });
    }

    updateSettingsSection() {
        if (!this.business) return;

        document.getElementById('businessName').value = this.business.name || '';
        document.getElementById('businessLocation').value = this.business.location || '';
        document.getElementById('businessDescription').value = this.business.description || '';
        document.getElementById('whatsappNumber').value = this.business.whatsapp_number || '';
        document.getElementById('storeUrl').value = this.business.store_url || '';
    }

    showProductModal(product = null) {
        this.editingProduct = product;
        const modal = document.getElementById('productModal');
        const title = document.getElementById('productModalTitle');
        const duplicateBtn = document.getElementById('duplicateProductBtn');
        
        // Setup modal tabs
        this.setupProductModalTabs();
        
        if (product) {
            title.textContent = 'Edit Product';
            duplicateBtn.style.display = 'inline-block';
            this.populateProductForm(product);
        } else {
            title.textContent = 'Add Product';
            duplicateBtn.style.display = 'none';
            this.resetProductForm();
        }
        
        modal.classList.remove('hidden');
    }

    setupProductModalTabs() {
        const tabBtns = document.querySelectorAll('.tab-btn');
        const tabContents = document.querySelectorAll('.tab-content');
        
        tabBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const targetTab = btn.dataset.tab;
                
                // Update tab buttons
                tabBtns.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                // Update tab contents
                tabContents.forEach(content => {
                    content.classList.remove('active');
                });
                document.getElementById(`${targetTab}-tab`).classList.add('active');
            });
        });
    }

    populateProductForm(product) {
        // Basic Info Tab
        document.getElementById('productName').value = product.name || '';
        document.getElementById('productCategory').value = product.category || '';
        document.getElementById('productDescription').value = product.description || '';
        document.getElementById('productImageUrl').value = product.image_url || '';
        document.getElementById('productTags').value = (product.tags || []).join(', ');
        document.getElementById('productFeatured').checked = product.is_featured || false;
        document.getElementById('productActive').checked = product.is_active !== false;
        
        // Pricing & Inventory Tab
        document.getElementById('productPrice').value = product.price || '';
        document.getElementById('productDiscountPrice').value = product.discount_price || '';
        document.getElementById('productStock').value = product.stock_quantity || 0;
        document.getElementById('productLowStockThreshold').value = product.low_stock_threshold || 5;
        document.getElementById('productMinOrder').value = product.min_order_quantity || 1;
        document.getElementById('productMaxOrder').value = product.max_order_quantity || '';
        document.getElementById('productSku').value = product.sku || '';
        document.getElementById('productWeight').value = product.weight || '';
        
        // Details & SEO Tab
        const dimensions = product.dimensions || {};
        document.getElementById('productLength').value = dimensions.length || '';
        document.getElementById('productWidth').value = dimensions.width || '';
        document.getElementById('productHeight').value = dimensions.height || '';
        document.getElementById('productMetaTitle').value = product.meta_title || '';
        document.getElementById('productMetaDescription').value = product.meta_description || '';
        document.getElementById('productNotes').value = product.internal_notes || '';
    }

    resetProductForm() {
        document.getElementById('productForm').reset();
        document.getElementById('productActive').checked = true;
        document.getElementById('productMinOrder').value = 1;
        document.getElementById('productLowStockThreshold').value = 5;
        
        // Reset to first tab
        document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
        document.querySelector('.tab-btn[data-tab="basic"]').classList.add('active');
        document.getElementById('basic-tab').classList.add('active');
    }

    async handleProductSubmit(e) {
        e.preventDefault();
        
        // Collect form data from all tabs
        const formData = {
            // Basic Info
            name: document.getElementById('productName').value.trim(),
            category: document.getElementById('productCategory').value,
            description: document.getElementById('productDescription').value.trim(),
            image_url: document.getElementById('productImageUrl').value.trim(),
            tags: document.getElementById('productTags').value.split(',').map(tag => tag.trim()).filter(tag => tag),
            is_featured: document.getElementById('productFeatured').checked,
            is_active: document.getElementById('productActive').checked,
            
            // Pricing & Inventory
            price: parseFloat(document.getElementById('productPrice').value),
            discount_price: document.getElementById('productDiscountPrice').value ? 
                           parseFloat(document.getElementById('productDiscountPrice').value) : null,
            stock_quantity: parseInt(document.getElementById('productStock').value) || 0,
            low_stock_threshold: parseInt(document.getElementById('productLowStockThreshold').value) || 5,
            min_order_quantity: parseInt(document.getElementById('productMinOrder').value) || 1,
            max_order_quantity: document.getElementById('productMaxOrder').value ? 
                               parseInt(document.getElementById('productMaxOrder').value) : null,
            sku: document.getElementById('productSku').value.trim(),
            weight: document.getElementById('productWeight').value ? 
                   parseFloat(document.getElementById('productWeight').value) : null,
            
            // Details & SEO
            dimensions: {
                length: document.getElementById('productLength').value ? 
                       parseFloat(document.getElementById('productLength').value) : null,
                width: document.getElementById('productWidth').value ? 
                      parseFloat(document.getElementById('productWidth').value) : null,
                height: document.getElementById('productHeight').value ? 
                       parseFloat(document.getElementById('productHeight').value) : null
            },
            meta_title: document.getElementById('productMetaTitle').value.trim(),
            meta_description: document.getElementById('productMetaDescription').value.trim(),
            internal_notes: document.getElementById('productNotes').value.trim()
        };

        // Validation
        if (!formData.name) {
            Utils.showError('Product name is required');
            return;
        }
        
        if (!formData.price || formData.price <= 0) {
            Utils.showError('Valid price is required');
            return;
        }
        
        if (formData.discount_price && formData.discount_price >= formData.price) {
            Utils.showError('Discount price must be less than regular price');
            return;
        }
        
        if (formData.max_order_quantity && formData.max_order_quantity < formData.min_order_quantity) {
            Utils.showError('Maximum order quantity must be greater than minimum');
            return;
        }

        try {
            Utils.showLoading();

            if (this.editingProduct) {
                await api.updateProduct(this.editingProduct.id, formData);
                Utils.showSuccess('Product updated successfully');
            } else {
                await api.createProduct(formData);
                Utils.showSuccess('Product created successfully');
            }

            this.closeModals();
            await this.loadProducts();

        } catch (error) {
            Utils.showError('Failed to save product: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async loadProducts() {
        try {
            // Show loading state
            const productsList = document.getElementById('productsList');
            if (productsList) {
                productsList.innerHTML = '<div class="loading-products">Loading products...</div>';
            }

            const response = await api.getProducts(this.currentFilters);
            this.products = response.products || response; // Handle both formats
            this.pagination = response.pagination;
            this.filteredProducts = this.products;
            this.updateProductsSection();
        } catch (error) {
            Utils.showError('Failed to load products: ' + error.message);
        }
    }

    setupAdvancedProductListeners() {
        // Search
        const searchInput = document.getElementById('productSearch');
        if (searchInput) {
            let searchTimeout;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.currentFilters.search = e.target.value;
                    this.loadProducts();
                }, 500);
            });
        }

        // Filters
        const filters = ['categoryFilter', 'stockFilter', 'featuredFilter'];
        filters.forEach(filterId => {
            const filter = document.getElementById(filterId);
            if (filter) {
                filter.addEventListener('change', (e) => {
                    const filterName = filterId.replace('Filter', '');
                    this.currentFilters[filterName] = e.target.value;
                    this.loadProducts();
                });
            }
        });

        // Sort
        const sortBy = document.getElementById('sortBy');
        const sortOrder = document.getElementById('sortOrder');
        if (sortBy) {
            sortBy.addEventListener('change', (e) => {
                this.currentFilters.sort_by = e.target.value;
                this.loadProducts();
            });
        }
        if (sortOrder) {
            sortOrder.addEventListener('change', (e) => {
                this.currentFilters.sort_order = e.target.value;
                this.loadProducts();
            });
        }

        // View toggle
        const viewBtns = document.querySelectorAll('.view-btn');
        viewBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                viewBtns.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.updateProductsSection();
            });
        });

        // Clear filters
        const clearFiltersBtn = document.getElementById('clearFiltersBtn');
        if (clearFiltersBtn) {
            clearFiltersBtn.addEventListener('click', () => {
                this.clearFilters();
            });
        }

        // Pagination
        const prevBtn = document.getElementById('prevPageBtn');
        const nextBtn = document.getElementById('nextPageBtn');
        if (prevBtn) {
            prevBtn.addEventListener('click', () => {
                if (this.pagination && this.pagination.page > 1) {
                    this.goToPage(this.pagination.page - 1);
                }
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener('click', () => {
                if (this.pagination && this.pagination.page < this.pagination.pages) {
                    this.goToPage(this.pagination.page + 1);
                }
            });
        }

        // Bulk actions
        const bulkActionsBtn = document.getElementById('bulkActionsBtn');
        if (bulkActionsBtn) {
            bulkActionsBtn.addEventListener('click', () => {
                this.showBulkActionsModal();
            });
        }

        // Analytics
        const analyticsBtn = document.getElementById('productAnalyticsBtn');
        if (analyticsBtn) {
            analyticsBtn.addEventListener('click', () => {
                this.showAnalyticsModal();
            });
        }
    }

    clearFilters() {
        this.currentFilters = { page: 1, limit: 20 };
        
        // Reset form elements
        document.getElementById('productSearch').value = '';
        document.getElementById('categoryFilter').value = '';
        document.getElementById('stockFilter').value = '';
        document.getElementById('featuredFilter').value = '';
        document.getElementById('sortBy').value = 'created_at';
        document.getElementById('sortOrder').value = 'desc';
        
        this.loadProducts();
    }

    goToPage(page) {
        this.currentFilters.page = page;
        this.loadProducts();
    }

    updateSelectedProducts() {
        const checkboxes = document.querySelectorAll('.product-checkbox:checked');
        const selectedCount = checkboxes.length;
        const bulkActionsBtn = document.getElementById('bulkActionsBtn');
        
        if (selectedCount > 0) {
            bulkActionsBtn.style.display = 'inline-block';
            bulkActionsBtn.textContent = `⚡ Bulk Actions (${selectedCount})`;
        } else {
            bulkActionsBtn.style.display = 'none';
        }
        
        this.selectedProducts = Array.from(checkboxes).map(cb => cb.value);
    }

    async duplicateProduct(productId) {
        try {
            Utils.showLoading();
            const result = await api.duplicateProduct(productId);
            Utils.showSuccess(`Product duplicated successfully! New SKU: ${result.sku}`);
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to duplicate product: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async toggleProductStatus(productId) {
        const product = this.products.find(p => p.id === productId);
        if (!product) return;

        try {
            await api.updateProduct(productId, { is_active: !product.is_active });
            Utils.showSuccess(`Product ${product.is_active ? 'deactivated' : 'activated'} successfully`);
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to update product status: ' + error.message);
        }
    }

    toggleProductMenu(productId) {
        // Close all other menus
        document.querySelectorAll('.product-menu').forEach(menu => {
            if (menu.id !== `menu-${productId}`) {
                menu.style.display = 'none';
            }
        });
        
        // Toggle current menu
        const menu = document.getElementById(`menu-${productId}`);
        menu.style.display = menu.style.display === 'block' ? 'none' : 'block';
    }

    showBulkActionsModal() {
        if (this.selectedProducts.length === 0) {
            Utils.showError('Please select products first');
            return;
        }
        
        document.getElementById('selectedCount').textContent = this.selectedProducts.length;
        document.getElementById('bulkActionsModal').classList.remove('hidden');
    }

    closeBulkModal() {
        document.getElementById('bulkActionsModal').classList.add('hidden');
    }

    async bulkUpdateStatus(isActive) {
        try {
            Utils.showLoading();
            await api.bulkUpdateProducts(this.selectedProducts, { is_active: isActive });
            Utils.showSuccess(`${this.selectedProducts.length} products ${isActive ? 'activated' : 'deactivated'}`);
            this.closeBulkModal();
            this.clearSelection();
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to update products: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async bulkUpdateFeatured(isFeatured) {
        try {
            Utils.showLoading();
            await api.bulkUpdateProducts(this.selectedProducts, { is_featured: isFeatured });
            Utils.showSuccess(`${this.selectedProducts.length} products ${isFeatured ? 'marked as featured' : 'removed from featured'}`);
            this.closeBulkModal();
            this.clearSelection();
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to update products: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async bulkUpdateCategory() {
        const category = document.getElementById('bulkCategory').value;
        if (!category) {
            Utils.showError('Please select a category');
            return;
        }

        try {
            Utils.showLoading();
            await api.bulkUpdateProducts(this.selectedProducts, { category });
            Utils.showSuccess(`${this.selectedProducts.length} products updated to ${category} category`);
            this.closeBulkModal();
            this.clearSelection();
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to update products: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async bulkDeleteProducts() {
        if (!confirm(`Are you sure you want to delete ${this.selectedProducts.length} products? This action cannot be undone.`)) {
            return;
        }

        try {
            Utils.showLoading();
            await api.bulkDeleteProducts(this.selectedProducts);
            Utils.showSuccess(`${this.selectedProducts.length} products deleted successfully`);
            this.closeBulkModal();
            this.clearSelection();
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to delete products: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    clearSelection() {
        document.querySelectorAll('.product-checkbox').forEach(cb => cb.checked = false);
        this.selectedProducts = [];
        this.updateSelectedProducts();
    }

    async showAnalyticsModal() {
        try {
            Utils.showLoading();
            const analytics = await api.getProductAnalytics();
            this.displayAnalytics(analytics);
            document.getElementById('analyticsModal').classList.remove('hidden');
        } catch (error) {
            Utils.showError('Failed to load analytics: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    displayAnalytics(analytics) {
        // Update summary cards
        document.getElementById('analyticsTotal').textContent = analytics.price_analysis.total_products;
        document.getElementById('analyticsAvgPrice').textContent = `KES ${analytics.price_analysis.average_price}`;
        document.getElementById('analyticsOutOfStock').textContent = analytics.out_of_stock_count;
        document.getElementById('analyticsLowStock').textContent = analytics.low_stock_products.length;

        // Top selling products
        const topSellingList = document.getElementById('topSellingList');
        topSellingList.innerHTML = '';
        analytics.top_selling_products.forEach(product => {
            const item = document.createElement('div');
            item.className = 'analytics-item';
            item.innerHTML = `
                <div class="item-info">
                    <strong>${product.name}</strong>
                    <span class="item-stats">
                        🛒 ${product.sales_count} sales | 👁️ ${product.views_count} views
                    </span>
                </div>
                <div class="item-stock">Stock: ${product.stock_quantity}</div>
            `;
            topSellingList.appendChild(item);
        });

        // Low stock products
        const lowStockList = document.getElementById('lowStockList');
        lowStockList.innerHTML = '';
        analytics.low_stock_products.forEach(product => {
            const item = document.createElement('div');
            item.className = 'analytics-item warning';
            item.innerHTML = `
                <div class="item-info">
                    <strong>${product.name}</strong>
                    <span class="item-warning">Only ${product.stock_quantity} left!</span>
                </div>
                <button onclick="dashboard.editProduct('${product.id}')" class="btn-secondary btn-small">Restock</button>
            `;
            lowStockList.appendChild(item);
        });

        // Category distribution
        const categoryChart = document.getElementById('categoryChart');
        categoryChart.innerHTML = '';
        analytics.category_distribution.forEach(category => {
            const bar = document.createElement('div');
            bar.className = 'chart-bar';
            const percentage = (category.count / analytics.price_analysis.total_products) * 100;
            bar.innerHTML = `
                <div class="bar-label">${category.category}</div>
                <div class="bar-container">
                    <div class="bar-fill" style="width: ${percentage}%"></div>
                    <span class="bar-value">${category.count}</span>
                </div>
            `;
            categoryChart.appendChild(bar);
        });
    }

    closeAnalyticsModal() {
        document.getElementById('analyticsModal').classList.add('hidden');
    }

    async loadOrders() {
        try {
            this.orders = await api.getOrders();
            this.updateOrdersSection();
        } catch (error) {
            Utils.showError('Failed to load orders: ' + error.message);
        }
    }

    async editProduct(productId) {
        const product = this.products.find(p => p.id === productId);
        if (product) {
            this.showProductModal(product);
        }
    }

    async deleteProduct(productId) {
        if (!confirm('Are you sure you want to delete this product?')) return;

        try {
            Utils.showLoading();
            await api.deleteProduct(productId);
            Utils.showSuccess('Product deleted successfully');
            await this.loadProducts();
        } catch (error) {
            Utils.showError('Failed to delete product: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async updateOrderStatus(orderId, newStatus) {
        if (!newStatus) return;

        try {
            await api.updateOrderStatus(orderId, newStatus);
            Utils.showSuccess('Order status updated');
            await this.loadOrders();
        } catch (error) {
            Utils.showError('Failed to update order status: ' + error.message);
        }
    }

    async handleBusinessUpdate(e) {
        e.preventDefault();
        
        const formData = {
            name: document.getElementById('businessName').value,
            location: document.getElementById('businessLocation').value,
            description: document.getElementById('businessDescription').value
        };

        try {
            Utils.showLoading();
            await api.updateBusiness(formData);
            Utils.showSuccess('Business settings updated successfully');
            this.business = await api.getBusiness();
        } catch (error) {
            Utils.showError('Failed to update business settings: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    async filterOrders(status) {
        try {
            this.orders = await api.getOrders(status);
            this.updateOrdersSection();
        } catch (error) {
            Utils.showError('Failed to filter orders: ' + error.message);
        }
    }

    async shareStore() {
        if (!this.business || !this.business.store_url) {
            Utils.showError('Store URL not available');
            return;
        }

        const message = Utils.generateWhatsAppMessage(
            this.business.name,
            [],
            0
        );
        
        const shareText = `Check out my store: ${this.business.store_url}`;
        
        if (navigator.share) {
            try {
                await navigator.share({
                    title: this.business.name,
                    text: shareText,
                    url: this.business.store_url
                });
            } catch (error) {
                // Fallback to copy
                this.copyStoreUrl();
            }
        } else {
            this.copyStoreUrl();
        }
    }

    async copyStoreUrl() {
        if (!this.business || !this.business.store_url) return;

        try {
            await Utils.copyToClipboard(this.business.store_url);
            Utils.showSuccess('Store URL copied to clipboard');
        } catch (error) {
            Utils.showError('Failed to copy URL');
        }
    }

    closeModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.classList.add('hidden');
        });
        this.editingProduct = null;
    }

    async loadCustomers() {
        try {
            const [customers, stats] = await Promise.all([
                api.getCustomers(),
                api.getCustomerStats()
            ]);
            
            this.customers = customers;
            this.updateCustomersSection(stats);
        } catch (error) {
            Utils.showError('Failed to load customers: ' + error.message);
        }
    }

    updateCustomersSection(stats) {
        // Update stats
        document.getElementById('totalCustomersCount').textContent = stats.total_customers;
        document.getElementById('repeatCustomersRate').textContent = `${stats.repeat_customer_rate.toFixed(1)}%`;
        
        // Update customers list
        const customersList = document.getElementById('customersList');
        customersList.innerHTML = '';

        if (this.customers.length === 0) {
            customersList.innerHTML = '<p class="no-data">No customers yet.</p>';
            return;
        }

        this.customers.forEach(customer => {
            const customerElement = document.createElement('div');
            customerElement.className = 'customer-card';
            customerElement.innerHTML = `
                <div class="customer-info">
                    <h3>${customer.name}</h3>
                    <p class="customer-phone">${customer.phone_masked}</p>
                    <div class="customer-stats">
                        <span class="stat">
                            <strong>${customer.total_orders}</strong> orders
                        </span>
                        <span class="stat">
                            <strong>${Utils.formatCurrency(customer.total_spent)}</strong> spent
                        </span>
                    </div>
                    <p class="customer-last-order">
                        Last order: ${customer.last_order_date ? Utils.formatDate(customer.last_order_date) : 'Never'}
                    </p>
                </div>
                <div class="customer-actions">
                    <button onclick="dashboard.viewCustomerDetails('${customer.id}')" class="btn-secondary">
                        View Details
                    </button>
                </div>
            `;
            customersList.appendChild(customerElement);
        });
    }

    async viewCustomerDetails(customerId) {
        try {
            const customer = await api.getCustomer(customerId);
            
            // Show customer details modal (you can implement this)
            alert(`Customer: ${customer.name}\nTotal Orders: ${customer.total_orders}\nTotal Spent: ${Utils.formatCurrency(customer.total_spent)}`);
            
        } catch (error) {
            Utils.showError('Failed to load customer details: ' + error.message);
        }
    }

    setupOnboardingEventListeners() {
        // Real-time preview updates
        document.getElementById('businessName')?.addEventListener('input', (e) => {
            document.getElementById('previewBusinessName').textContent = e.target.value || 'Your Business Name';
        });
        
        document.getElementById('businessDescription')?.addEventListener('input', (e) => {
            document.getElementById('previewDescription').textContent = e.target.value || 'Your business description will appear here';
        });
        
        document.getElementById('whatsappNumber')?.addEventListener('input', (e) => {
            document.getElementById('previewWhatsApp').textContent = e.target.value || '+254XXXXXXXXX';
        });
        
        document.getElementById('businessLocation')?.addEventListener('input', (e) => {
            document.getElementById('previewLocation').textContent = e.target.value || 'Your Location';
        });
        
        // Theme selection
        document.querySelectorAll('.theme-option').forEach(option => {
            option.addEventListener('click', () => {
                document.querySelectorAll('.theme-option').forEach(o => o.classList.remove('active'));
                option.classList.add('active');
                this.selectedTheme = option.dataset.theme;
            });
        });
        
        // Phone number formatting
        document.getElementById('whatsappNumber')?.addEventListener('blur', (e) => {
            e.target.value = Utils.formatPhoneNumber(e.target.value);
        });
    }

    nextOnboardingStep() {
        const currentStep = document.querySelector('.onboarding-step.active');
        const currentStepNum = parseInt(currentStep.id.replace('step', ''));
        
        // Validate current step
        if (!this.validateOnboardingStep(currentStepNum)) {
            return;
        }
        
        if (currentStepNum === 3) {
            // Create business and product
            this.completeOnboarding();
            return;
        }
        
        // Move to next step
        currentStep.classList.remove('active');
        document.getElementById(`step${currentStepNum + 1}`).classList.add('active');
        
        // Update progress bar
        document.querySelectorAll('.progress-step').forEach((step, index) => {
            if (index <= currentStepNum) {
                step.classList.add('active');
            }
        });
    }

    prevOnboardingStep() {
        const currentStep = document.querySelector('.onboarding-step.active');
        const currentStepNum = parseInt(currentStep.id.replace('step', ''));
        
        if (currentStepNum === 1) return;
        
        // Move to previous step
        currentStep.classList.remove('active');
        document.getElementById(`step${currentStepNum - 1}`).classList.add('active');
        
        // Update progress bar
        document.querySelectorAll('.progress-step').forEach((step, index) => {
            if (index < currentStepNum - 1) {
                step.classList.add('active');
            } else {
                step.classList.remove('active');
            }
        });
    }

    validateOnboardingStep(stepNum) {
        switch (stepNum) {
            case 1:
                const businessName = document.getElementById('businessName').value;
                const whatsappNumber = document.getElementById('whatsappNumber').value;
                const businessLocation = document.getElementById('businessLocation').value;
                
                if (!businessName.trim()) {
                    Utils.showError('Please enter your business name');
                    return false;
                }
                
                if (!Utils.isValidKenyanPhone(whatsappNumber)) {
                    Utils.showError('Please enter a valid WhatsApp number');
                    return false;
                }
                
                if (!businessLocation.trim()) {
                    Utils.showError('Please enter your business location');
                    return false;
                }
                
                return true;
                
            case 2:
                // Step 2 is optional customization
                return true;
                
            case 3:
                const productName = document.getElementById('productName').value;
                const productPrice = document.getElementById('productPrice').value;
                
                if (!productName.trim()) {
                    Utils.showError('Please enter a product name');
                    return false;
                }
                
                if (!productPrice || parseFloat(productPrice) <= 0) {
                    Utils.showError('Please enter a valid product price');
                    return false;
                }
                
                return true;
                
            default:
                return true;
        }
    }

    async completeOnboarding() {
        try {
            Utils.showLoading();
            
            // Collect business data
            const businessData = {
                name: document.getElementById('businessName').value,
                whatsapp_number: document.getElementById('whatsappNumber').value,
                location: document.getElementById('businessLocation').value,
                description: document.getElementById('businessDescription').value,
                currency: document.getElementById('currency').value,
                category: document.getElementById('businessCategory').value,
                business_hours: document.getElementById('businessHours').value,
                welcome_message: document.getElementById('welcomeMessage').value,
                theme: this.selectedTheme || 'green'
            };
            
            // Create business
            const businessResult = await api.createBusiness(businessData);
            
            // Collect product data
            const productData = {
                name: document.getElementById('productName').value,
                price: parseFloat(document.getElementById('productPrice').value),
                description: document.getElementById('productDescription').value,
                stock_quantity: parseInt(document.getElementById('productStock').value) || 0,
                category: document.getElementById('productCategory').value,
                image_url: document.getElementById('productImage').value
            };
            
            // Create first product
            await api.createProduct(productData);
            
            // Show success step
            document.querySelector('.onboarding-step.active').classList.remove('active');
            document.getElementById('step4').classList.add('active');
            
            // Update progress bar
            document.querySelectorAll('.progress-step').forEach(step => {
                step.classList.add('active');
            });
            
            // Set store URL
            document.getElementById('generatedStoreUrl').value = businessResult.store_url;
            
            Utils.showSuccess('🎉 Your store has been created successfully!');
            
        } catch (error) {
            Utils.showError('Failed to create store: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    completedOnboarding() {
        // Restore the original dashboard layout and load data
        this.restoreDashboardLayout();
        this.loadDashboardData();
        this.switchSection('overview');
    }

    copyStoreUrl() {
        const urlInput = document.getElementById('generatedStoreUrl');
        Utils.copyToClipboard(urlInput.value);
        Utils.showSuccess('Store URL copied to clipboard!');
    }

    testWhatsApp() {
        const storeUrl = document.getElementById('generatedStoreUrl').value;
        const message = `Check out my new WhatsApp store: ${storeUrl}`;
        Utils.openWhatsApp(document.getElementById('whatsappNumber').value, encodeURIComponent(message));
    }

    showWelcomeGuide() {
        // Show helpful tips for new users
        const welcomeHTML = `
            <div class="welcome-guide">
                <div class="guide-header">
                    <h3>🎉 Welcome to your dashboard!</h3>
                    <button onclick="this.parentElement.parentElement.remove()" class="close-guide">×</button>
                </div>
                <div class="guide-content">
                    <p>Your store is now live! Here are some quick tips to get started:</p>
                    <div class="quick-tips">
                        <div class="tip">
                            <span class="tip-icon">📦</span>
                            <div>
                                <strong>Add more products</strong>
                                <p>Go to Products section to add your inventory</p>
                            </div>
                        </div>
                        <div class="tip">
                            <span class="tip-icon">🔗</span>
                            <div>
                                <strong>Share your store</strong>
                                <p>Copy your store link from Settings and share it</p>
                            </div>
                        </div>
                        <div class="tip">
                            <span class="tip-icon">💰</span>
                            <div>
                                <strong>Set up payments</strong>
                                <p>Configure M-Pesa for instant payments</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        const overviewSection = document.getElementById('overview');
        overviewSection.insertAdjacentHTML('afterbegin', welcomeHTML);
    }

    logout() {
        Utils.removeToken();
        window.location.href = '/';
    }
}

// Global functions for HTML onclick events
function closeProductModal() {
    dashboard.closeModals();
}

    // Image upload functionality
    setupImageUpload() {
        const imagePreview = document.getElementById('imagePreview');
        const imageFile = document.getElementById('productImageFile');
        const previewImage = document.getElementById('previewImage');
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        const imageUrlInput = document.getElementById('productImageUrl');

        if (!imagePreview || !imageFile) return;

        // Click to upload
        imagePreview.addEventListener('click', () => {
            if (!imagePreview.classList.contains('uploading')) {
                imageFile.click();
            }
        });

        // File selection
        imageFile.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                this.handleImageUpload(file);
            }
        });

        // Drag and drop
        imagePreview.addEventListener('dragover', (e) => {
            e.preventDefault();
            imagePreview.classList.add('drag-over');
        });

        imagePreview.addEventListener('dragleave', () => {
            imagePreview.classList.remove('drag-over');
        });

        imagePreview.addEventListener('drop', (e) => {
            e.preventDefault();
            imagePreview.classList.remove('drag-over');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleImageUpload(files[0]);
            }
        });
    }

    async handleImageUpload(file) {
        const imagePreview = document.getElementById('imagePreview');
        const previewImage = document.getElementById('previewImage');
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');
        const imageUrlInput = document.getElementById('productImageUrl');
        const imageActions = document.querySelector('.image-actions');
        const uploadPlaceholder = document.querySelector('.upload-placeholder');

        // Validate file
        const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];
        if (!allowedTypes.includes(file.type)) {
            Utils.showError('Please select a JPEG, PNG, or WebP image');
            return;
        }

        const maxSize = 5 * 1024 * 1024; // 5MB
        if (file.size > maxSize) {
            Utils.showError('Image size must be less than 5MB');
            return;
        }

        try {
            // Show upload state
            imagePreview.classList.add('uploading');
            uploadProgress.style.display = 'block';
            progressFill.style.width = '0%';
            progressText.textContent = '0%';

            // Upload image
            const response = await api.uploadProductImage(file, (progress) => {
                progressFill.style.width = `${progress}%`;
                progressText.textContent = `${Math.round(progress)}%`;
            });

            // Show preview
            const reader = new FileReader();
            reader.onload = (e) => {
                previewImage.src = e.target.result;
                previewImage.style.display = 'block';
                uploadPlaceholder.style.display = 'none';
                imageActions.style.display = 'flex';
                imagePreview.classList.add('has-image');
            };
            reader.readAsDataURL(file);

            // Set the image URL
            imageUrlInput.value = `${CONFIG.API_BASE_URL}${response.image_url}`;

            Utils.showSuccess('Image uploaded successfully');

        } catch (error) {
            Utils.showError('Failed to upload image: ' + error.message);
        } finally {
            // Hide upload state
            imagePreview.classList.remove('uploading');
            uploadProgress.style.display = 'none';
        }
    }

    changeImage() {
        const imageFile = document.getElementById('productImageFile');
        if (imageFile) {
            imageFile.click();
        }
    }

    removeImage() {
        const imagePreview = document.getElementById('imagePreview');
        const previewImage = document.getElementById('previewImage');
        const imageUrlInput = document.getElementById('productImageUrl');
        const imageActions = document.querySelector('.image-actions');
        const uploadPlaceholder = document.querySelector('.upload-placeholder');

        // Reset to placeholder state
        previewImage.style.display = 'none';
        previewImage.src = '';
        uploadPlaceholder.style.display = 'block';
        imageActions.style.display = 'none';
        imagePreview.classList.remove('has-image');
        imageUrlInput.value = '';

        // Clear file input
        const imageFile = document.getElementById('productImageFile');
        if (imageFile) {
            imageFile.value = '';
        }
    }

    // Lazy loading for product images
    setupLazyLoading() {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    const src = img.dataset.src;
                    if (src) {
                        img.src = src;
                        img.classList.remove('product-image-placeholder');
                        observer.unobserve(img);
                    }
                }
            });
        });

        // Observe all product images
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    }

    // Performance optimization: Debounced search
    setupDebouncedSearch() {
        const searchInput = document.getElementById('productSearch');
        if (searchInput) {
            let searchTimeout;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.currentFilters.search = e.target.value;
                    this.currentFilters.page = 1; // Reset to first page
                    this.loadProducts();
                }, 300); // 300ms delay
            });
        }
    }

    // Virtual scrolling for large product lists (future enhancement)
    setupVirtualScrolling() {
        // This would be implemented for very large product catalogs
        // For now, we use pagination which is more suitable for most use cases
    }
}

// Global functions for HTML onclick events
function closeProductModal() {
    dashboard.closeModals();
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new Dashboard();
});