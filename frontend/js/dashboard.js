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

        // Copy store URL
        const copyUrlBtn = document.getElementById('copyUrlBtn');
        if (copyUrlBtn) {
            copyUrlBtn.addEventListener('click', () => {
                this.copyStoreUrl();
            });
        }
    }

    // Image upload functionality
    setupImageUpload() {
        const imagePreview = document.getElementById('imagePreview');
        const imageFile = document.getElementById('productImageFile');

        if (!imagePreview || !imageFile) {
            return;
        }

        // Remove existing event listeners to prevent duplicates
        const newImagePreview = imagePreview.cloneNode(true);
        const newImageFile = imageFile.cloneNode(true);
        imagePreview.parentNode.replaceChild(newImagePreview, imagePreview);
        imageFile.parentNode.replaceChild(newImageFile, imageFile);

        // Get the new elements
        const freshImagePreview = document.getElementById('imagePreview');
        const freshImageFile = document.getElementById('productImageFile');

        // Click to upload
        freshImagePreview.addEventListener('click', () => {
            if (!freshImagePreview.classList.contains('uploading')) {
                freshImageFile.click();
            }
        });

        // File selection
        freshImageFile.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                this.handleImageUpload(file);
            }
        });

        // Drag and drop
        freshImagePreview.addEventListener('dragover', (e) => {
            e.preventDefault();
            freshImagePreview.classList.add('drag-over');
        });

        freshImagePreview.addEventListener('dragleave', () => {
            freshImagePreview.classList.remove('drag-over');
        });

        freshImagePreview.addEventListener('drop', (e) => {
            e.preventDefault();
            freshImagePreview.classList.remove('drag-over');
            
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

            // Set the image URL - store the relative path
            imageUrlInput.value = response.image_url;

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

    // Modal tabs functionality
    setupModalTabs() {
        const tabButtons = document.querySelectorAll('.tab-btn');
        const tabContents = document.querySelectorAll('.tab-content');

        tabButtons.forEach(button => {
            button.addEventListener('click', () => {
                const targetTab = button.dataset.tab;

                // Remove active class from all tabs and contents
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));

                // Add active class to clicked tab and corresponding content
                button.classList.add('active');
                const targetContent = document.getElementById(`${targetTab}-tab`);
                if (targetContent) {
                    targetContent.classList.add('active');
                }
            });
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

    async loadDashboardData() {
        Performance.start('Dashboard Load');
        
        try {
            // Show skeleton UI immediately
            this.showSkeletonUI();
            
            // Try to load business data
            try {
                Performance.start('Business Load');
                this.business = await api.getBusiness();
                Performance.end('Business Load');
                
                // Business exists, load dashboard progressively
                await this.loadDashboardProgressively();
                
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
            Performance.end('Dashboard Load');
        }
    }

    showSkeletonUI() {
        // Show skeleton loading for immediate feedback
        const sections = ['overview', 'products', 'orders'];
        sections.forEach(section => {
            const element = document.getElementById(section);
            if (element) {
                element.classList.add('loading-skeleton');
            }
        });
    }

    hideSkeletonUI() {
        // Hide skeleton loading
        const sections = ['overview', 'products', 'orders'];
        sections.forEach(section => {
            const element = document.getElementById(section);
            if (element) {
                element.classList.remove('loading-skeleton');
            }
        });
    }

    async loadDashboardProgressively() {
        try {
            // Phase 1: Load and show overview immediately (most important)
            Performance.start('Phase 1 - Overview');
            try {
                const dashboardData = await api.getDashboardData();
                this.updateOverviewSection(dashboardData);
                Performance.end('Phase 1 - Overview');
            } catch (error) {
                console.warn('Overview loading failed:', error);
            }
            
            // Phase 2: Load products (second priority)
            Performance.start('Phase 2 - Products');
            try {
                const products = await this.loadProductsData();
                this.products = products.products || products;
                this.pagination = products.pagination;
                this.filteredProducts = this.products;
                this.updateProductsSection();
                Performance.end('Phase 2 - Products');
            } catch (error) {
                console.warn('Products loading failed:', error);
            }
            
            // Phase 3: Load remaining data (lowest priority)
            Performance.start('Phase 3 - Secondary Data');
            try {
                const [orders, categories] = await Promise.all([
                    api.getOrders().catch(() => []),
                    api.getProductCategories().catch(() => [])
                ]);
                
                this.orders = orders;
                this.updateOrdersSection();
                this.updateSettingsSection();
                this.updateCategoryFilter(categories);
                Performance.end('Phase 3 - Secondary Data');
            } catch (error) {
                console.warn('Secondary data loading failed:', error);
            }
            
            // Hide skeleton UI
            this.hideSkeletonUI();
            
            // Show welcome message for new businesses
            if (this.products.length === 0) {
                this.showWelcomeGuide();
            }
            
        } catch (error) {
            Utils.showError('Failed to load dashboard: ' + error.message);
        }
    }

    async loadFullDashboard() {
        try {
            // Load critical data first (business stats)
            Performance.start('Critical Data Load');
            const dashboardData = await api.getDashboardData();
            Performance.end('Critical Data Load');
            
            // Update overview immediately
            this.updateOverviewSection(dashboardData);
            
            // Load remaining data in background
            Performance.start('Background Data Load');
            this.loadBackgroundData();
            Performance.end('Background Data Load');
            
        } catch (error) {
            Utils.showError('Failed to load dashboard data: ' + error.message);
        }
    }

    async loadBackgroundData() {
        try {
            // Load non-critical data in parallel
            const [products, orders, categories] = await Promise.all([
                this.loadProductsData().catch(() => ({ products: [], pagination: null })),
                api.getOrders().catch(() => []),
                api.getProductCategories().catch(() => [])
            ]);

            // Store the data
            this.products = products.products || products;
            this.pagination = products.pagination;
            this.filteredProducts = this.products;
            this.orders = orders;

            // Update UI sections progressively
            this.updateProductsSection();
            this.updateOrdersSection();
            this.updateSettingsSection();
            this.updateCategoryFilter(categories);
            
            // Show welcome message for new businesses
            if (this.products.length === 0) {
                this.showWelcomeGuide();
            }
            
        } catch (error) {
            console.warn('Background data loading failed:', error);
        }
    }

    // Optimized method that returns data without UI updates (for parallel loading)
    async loadProductsData() {
        try {
            return await api.getProducts(this.currentFilters);
        } catch (error) {
            throw new Error('Failed to load products: ' + error.message);
        }
    }

    async loadProducts(showLoading = true) {
        try {
            // Show loading state only if requested
            if (showLoading) {
                const productsList = document.getElementById('productsList');
                if (productsList) {
                    productsList.innerHTML = '<div class="loading-products">Loading products...</div>';
                }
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

    async loadProductCategories(showLoading = true) {
        try {
            const categories = await api.getProductCategories();
            this.updateCategoryFilter(categories);
            return categories;
        } catch (error) {
            if (showLoading) {
                console.error('Failed to load categories:', error);
            }
            return [];
        }
    }

    updateCategoryFilter(categories) {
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
    }

    showBusinessOnboarding() {
        // Simple onboarding for now
        const onboardingHTML = `
            <div class="business-creation">
                <h2>Create Your Business</h2>
                <form id="businessCreationForm">
                    <div class="form-group">
                        <label for="businessName">Business Name</label>
                        <input type="text" id="businessName" required>
                    </div>
                    <div class="form-group">
                        <label for="whatsappNumber">WhatsApp Number</label>
                        <input type="tel" id="whatsappNumber" required>
                    </div>
                    <div class="form-group">
                        <label for="businessLocation">Location</label>
                        <input type="text" id="businessLocation" required>
                    </div>
                    <div class="form-group">
                        <label for="businessDescription">Description</label>
                        <textarea id="businessDescription"></textarea>
                    </div>
                    <button type="submit" class="btn-primary">Create Business</button>
                </form>
            </div>
        `;
        
        document.querySelector('.app-main').innerHTML = onboardingHTML;
        
        // Setup form handler
        document.getElementById('businessCreationForm').addEventListener('submit', (e) => {
            this.handleBusinessCreation(e);
        });
    }

    async handleBusinessCreation(e) {
        e.preventDefault();
        
        const businessData = {
            name: document.getElementById('businessName').value,
            whatsapp_number: document.getElementById('whatsappNumber').value,
            location: document.getElementById('businessLocation').value,
            description: document.getElementById('businessDescription').value,
            currency: 'KES'
        };

        try {
            Utils.showLoading();
            
            await api.createBusiness(businessData);
            
            Utils.showSuccess('Business created successfully! 🎉');
            
            // Reload the page to show dashboard
            window.location.reload();
            
        } catch (error) {
            Utils.showError('Failed to create business: ' + error.message);
        } finally {
            Utils.hideLoading();
        }
    }

    switchSection(sectionName) {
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
    }

    updateOverviewSection(data) {
        if (!data) return;
        
        // Use backend-provided statistics instead of frontend array lengths
        document.getElementById('totalRevenue').textContent = Utils.formatCurrency(data.total_revenue || 0);
        document.getElementById('pendingOrders').textContent = data.order_stats?.pending || 0;
        document.getElementById('totalProducts').textContent = data.total_products || 0;
        document.getElementById('totalCustomers').textContent = data.total_customers || 0;
        
        // Update additional stats if elements exist
        const activeProductsEl = document.getElementById('activeProducts');
        const lowStockProductsEl = document.getElementById('lowStockProducts');
        
        if (activeProductsEl) {
            activeProductsEl.textContent = data.active_products || 0;
        }
        if (lowStockProductsEl) {
            lowStockProductsEl.textContent = data.low_stock_products || 0;
        }
    }

    updateProductsSection() {
        const productsList = document.getElementById('productsList');
        
        if (!productsList) return;

        if (this.products.length === 0) {
            productsList.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">📦</div>
                    <h3>No products yet</h3>
                    <p>Start by adding your first product to your store</p>
                    <button class="btn-primary" onclick="dashboard.showProductModal()">
                        Add Your First Product
                    </button>
                </div>
            `;
        } else {
            // Render products
            const productsHTML = this.products.map((product, index) => 
                this.renderProductCard(product, index)
            ).join('');
            
            productsList.innerHTML = productsHTML;
        }
    }

    renderProductCard(product, index) {
        const imageUrl = Utils.getImageUrl(product.image_url);
        
        return `
            <div class="product-card" data-product-id="${product.id}">
                <div class="product-image-container">
                    <img 
                        class="product-image" 
                        src="${imageUrl}"
                        alt="${product.name}"
                        loading="lazy"
                        decoding="async"
                        onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';"
                    >
                    <div class="image-placeholder" style="display: none;">📦</div>
                    <div class="product-badges">
                        ${product.is_featured ? '<span class="badge featured">⭐ Featured</span>' : ''}
                        ${!product.is_active ? '<span class="badge inactive">Inactive</span>' : ''}
                        ${product.stock_quantity === 0 ? '<span class="badge out-of-stock">Out of Stock</span>' : ''}
                    </div>
                    <div class="product-actions">
                        <button class="action-btn" onclick="dashboard.editProduct('${product.id}')" title="Edit">
                            ✏️
                        </button>
                        <button class="action-btn" onclick="dashboard.duplicateProduct('${product.id}')" title="Duplicate">
                            📋
                        </button>
                        <button class="action-btn danger" onclick="dashboard.deleteProduct('${product.id}')" title="Delete">
                            🗑️
                        </button>
                    </div>
                </div>
                
                <div class="product-info">
                    <h3 class="product-name">${product.name}</h3>
                    <div class="product-pricing">
                        ${product.discount_price ? 
                            `<span class="price-original">KES ${product.price}</span>
                             <span class="price-discount">KES ${product.discount_price}</span>` :
                            `<span class="price">KES ${product.price}</span>`
                        }
                    </div>
                    <div class="product-meta">
                        <span class="stock">Stock: ${product.stock_quantity}</span>
                        ${product.category ? `<span class="category">${product.category}</span>` : ''}
                    </div>
                </div>
            </div>
        `;
    }

    updateOrdersSection() {
        // Simple orders display
        const ordersList = document.getElementById('ordersList');
        if (ordersList && this.orders) {
            if (this.orders.length === 0) {
                ordersList.innerHTML = '<p>No orders yet.</p>';
            } else {
                ordersList.innerHTML = this.orders.map(order => `
                    <div class="order-card">
                        <h4>#${order.order_number}</h4>
                        <p>${order.customer_name} - ${Utils.formatCurrency(order.total)}</p>
                        <span class="status-${order.status}">${order.status}</span>
                    </div>
                `).join('');
            }
        }
    }

    updateSettingsSection() {
        if (!this.business) return;

        const businessName = document.getElementById('businessName');
        const businessLocation = document.getElementById('businessLocation');
        const businessDescription = document.getElementById('businessDescription');
        const whatsappNumber = document.getElementById('whatsappNumber');
        const storeUrl = document.getElementById('storeUrl');

        if (businessName) businessName.value = this.business.name || '';
        if (businessLocation) businessLocation.value = this.business.location || '';
        if (businessDescription) businessDescription.value = this.business.description || '';
        if (whatsappNumber) whatsappNumber.value = this.business.whatsapp_number || '';
        if (storeUrl) storeUrl.value = this.business.store_url || '';
    }

    showProductModal(product = null) {
        const modal = document.getElementById('productModal');
        const modalTitle = document.getElementById('productModalTitle');
        const form = document.getElementById('productForm');
        
        if (!modal || !form) {
            return;
        }

        // Reset form and image upload
        form.reset();
        this.removeImage();
        this.editingProduct = product;

        // Set modal title
        modalTitle.textContent = product ? 'Edit Product' : 'Add Product';

        // Fill form if editing
        if (product) {
            this.fillProductForm(product);
        }

        // Show modal
        modal.classList.remove('hidden');
        
        // Setup image upload for this modal instance
        this.setupImageUpload();
    }

    fillProductForm(product) {
        // Fill basic info
        document.getElementById('productName').value = product.name || '';
        document.getElementById('productCategory').value = product.category || '';
        document.getElementById('productDescription').value = product.description || '';
        document.getElementById('productTags').value = (product.tags || []).join(', ');
        
        // Fill pricing
        document.getElementById('productPrice').value = product.price || '';
        document.getElementById('productDiscountPrice').value = product.discount_price || '';
        document.getElementById('productStock').value = product.stock_quantity || '';
        document.getElementById('productSku').value = product.sku || '';
        
        // Fill checkboxes
        document.getElementById('productFeatured').checked = product.is_featured || false;
        document.getElementById('productActive').checked = product.is_active !== false;
        
        // Handle image
        if (product.image_url) {
            this.setProductImage(product.image_url);
        }
    }

    setProductImage(imageUrl) {
        const imagePreview = document.getElementById('imagePreview');
        const previewImage = document.getElementById('previewImage');
        const imageUrlInput = document.getElementById('productImageUrl');
        const imageActions = document.querySelector('.image-actions');
        const uploadPlaceholder = document.querySelector('.upload-placeholder');

        if (imageUrl && previewImage && imagePreview) {
            // Use utility function to get the correct display URL
            const displayUrl = Utils.getImageUrl(imageUrl);
            
            previewImage.src = displayUrl;
            previewImage.style.display = 'block';
            uploadPlaceholder.style.display = 'none';
            imageActions.style.display = 'flex';
            imagePreview.classList.add('has-image');
            
            // Store the original relative path in the input
            imageUrlInput.value = imageUrl;
        }
    }

    async handleProductSubmit(e) {
        e.preventDefault();
        
        // Custom validation to handle tabbed interface
        const validationResult = this.validateProductForm();
        if (!validationResult.isValid) {
            // Switch to the tab containing the invalid field
            this.switchToTab(validationResult.tabId);
            // Focus on the invalid field
            const invalidField = document.getElementById(validationResult.fieldId);
            if (invalidField) {
                invalidField.focus();
                invalidField.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
            Utils.showError(validationResult.message);
            return;
        }
        
        // Collect form data - only include fields that exist in ProductCreate model
        const formData = {
            name: document.getElementById('productName').value.trim(),
            price: parseFloat(document.getElementById('productPrice').value),
            description: document.getElementById('productDescription').value.trim() || null,
            image_url: document.getElementById('productImageUrl').value.trim() || null,
            stock_quantity: parseInt(document.getElementById('productStock').value) || 0,
            category: document.getElementById('productCategory').value || null,
            sku: document.getElementById('productSku').value.trim() || null,
            weight: document.getElementById('productWeight').value ? 
                   parseFloat(document.getElementById('productWeight').value) : null,
            tags: document.getElementById('productTags').value.split(',').map(tag => tag.trim()).filter(tag => tag),
            discount_price: document.getElementById('productDiscountPrice').value ? 
                           parseFloat(document.getElementById('productDiscountPrice').value) : null,
            min_order_quantity: parseInt(document.getElementById('productMinOrder').value) || 1,
            max_order_quantity: document.getElementById('productMaxOrder').value ? 
                               parseInt(document.getElementById('productMaxOrder').value) : null,
            low_stock_threshold: parseInt(document.getElementById('productLowStockThreshold').value) || 5,
            is_featured: document.getElementById('productFeatured').checked,
            meta_title: document.getElementById('productMetaTitle').value.trim() || null,
            meta_description: document.getElementById('productMetaDescription').value.trim() || null
        };

        // Format dimensions as string if any dimension is provided
        const length = document.getElementById('productLength').value;
        const width = document.getElementById('productWidth').value;
        const height = document.getElementById('productHeight').value;
        
        if (length || width || height) {
            const l = length ? parseFloat(length) : 0;
            const w = width ? parseFloat(width) : 0;
            const h = height ? parseFloat(height) : 0;
            formData.dimensions = `${l}x${w}x${h}`;
        }

        // Remove null values and empty strings
        Object.keys(formData).forEach(key => {
            if (formData[key] === null || formData[key] === '') {
                delete formData[key];
            }
        });

        console.log('Form data to submit:', formData);

        try {
            Utils.showLoading();

            if (this.editingProduct) {
                await api.updateProduct(this.editingProduct.id, formData);
                Utils.showSuccess('Product updated successfully');
            } else {
                const result = await api.createProduct(formData);
                Utils.showSuccess('Product created successfully');
            }

            this.closeModals();
            await this.loadProducts();

        } catch (error) {
            // Handle validation errors
            if (error.message && error.message.includes('422')) {
                Utils.showError('Please check your input data and try again');
            } else {
                Utils.showError('Failed to save product: ' + error.message);
            }
        } finally {
            Utils.hideLoading();
        }
    }

    validateProductForm() {
        // Clear previous validation states
        document.querySelectorAll('.form-group input, .form-group select, .form-group textarea').forEach(field => {
            field.classList.remove('invalid');
        });
        document.querySelectorAll('.tab-btn').forEach(tab => {
            tab.classList.remove('has-error');
        });
        document.querySelectorAll('.error-message').forEach(msg => {
            msg.remove();
        });

        // Basic Info Tab validation
        const name = document.getElementById('productName').value.trim();
        if (!name) {
            this.addFieldError('productName', 'Product name is required');
            return {
                isValid: false,
                message: 'Product name is required',
                tabId: 'basic',
                fieldId: 'productName'
            };
        }

        // Pricing & Inventory Tab validation
        const price = document.getElementById('productPrice').value;
        if (!price || parseFloat(price) <= 0) {
            this.addFieldError('productPrice', 'Valid price is required');
            return {
                isValid: false,
                message: 'Valid price is required',
                tabId: 'pricing',
                fieldId: 'productPrice'
            };
        }

        const stock = document.getElementById('productStock').value;
        if (!stock || parseInt(stock) < 0) {
            this.addFieldError('productStock', 'Valid stock quantity is required');
            return {
                isValid: false,
                message: 'Valid stock quantity is required',
                tabId: 'pricing',
                fieldId: 'productStock'
            };
        }

        const discountPrice = document.getElementById('productDiscountPrice').value;
        if (discountPrice && parseFloat(discountPrice) >= parseFloat(price)) {
            this.addFieldError('productDiscountPrice', 'Discount price must be less than regular price');
            return {
                isValid: false,
                message: 'Discount price must be less than regular price',
                tabId: 'pricing',
                fieldId: 'productDiscountPrice'
            };
        }

        const minOrder = document.getElementById('productMinOrder').value;
        const maxOrder = document.getElementById('productMaxOrder').value;
        if (minOrder && maxOrder && parseInt(minOrder) > parseInt(maxOrder)) {
            this.addFieldError('productMinOrder', 'Minimum order cannot be greater than maximum');
            return {
                isValid: false,
                message: 'Minimum order quantity cannot be greater than maximum',
                tabId: 'pricing',
                fieldId: 'productMinOrder'
            };
        }

        return { isValid: true };
    }

    addFieldError(fieldId, message) {
        const field = document.getElementById(fieldId);
        if (field) {
            field.classList.add('invalid');
            
            // Add error message
            const errorMsg = document.createElement('span');
            errorMsg.className = 'error-message';
            errorMsg.textContent = message;
            field.parentNode.appendChild(errorMsg);

            // Mark the tab as having an error
            const tabContent = field.closest('.tab-content');
            if (tabContent) {
                const tabId = tabContent.id.replace('-tab', '');
                const tabBtn = document.querySelector(`[data-tab="${tabId}"]`);
                if (tabBtn) {
                    tabBtn.classList.add('has-error');
                }
            }
        }
    }

    switchToTab(tabId) {
        // Remove active class from all tabs and contents
        document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

        // Activate the target tab
        const targetBtn = document.querySelector(`[data-tab="${tabId}"]`);
        const targetContent = document.getElementById(`${tabId}-tab`);

        if (targetBtn && targetContent) {
            targetBtn.classList.add('active');
            targetContent.classList.add('active');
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

    async shareStore() {
        if (!this.business || !this.business.store_url) {
            Utils.showError('Store URL not available');
            return;
        }

        const shareText = `Check out my store: ${this.business.store_url}`;
        
        if (navigator.share) {
            try {
                await navigator.share({
                    title: this.business.name,
                    text: shareText,
                    url: this.business.store_url
                });
            } catch (error) {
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
                    </div>
                </div>
            </div>
        `;
        
        const overviewSection = document.getElementById('overview');
        if (overviewSection) {
            overviewSection.insertAdjacentHTML('afterbegin', welcomeHTML);
        }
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

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new Dashboard();
});