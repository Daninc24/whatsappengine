// Public store functionality
class Store {
    constructor() {
        this.storeData = null;
        this.cart = [];
        this.selectedProduct = null;
        
        this.init();
    }

    async init() {
        // Get store slug from URL query parameter
        const urlParams = new URLSearchParams(window.location.search);
        const storeSlug = urlParams.get('slug');
        
        if (!storeSlug) {
            this.showError('Invalid store URL - missing store identifier');
            return;
        }

        // Load store data
        await this.loadStore(storeSlug);
        
        // Setup event listeners
        this.setupEventListeners();
    }

    async loadStore(storeSlug) {
        try {
            Utils.showLoading();
            
            // Call the actual API to get store data
            this.storeData = await api.getPublicStore(storeSlug);
            
            if (this.storeData) {
                this.renderStore();
            } else {
                this.showError('Store not found');
            }
            
        } catch (error) {
            console.error('Failed to load store:', error);
            if (error.message.includes('404')) {
                this.showError('Store not found or is no longer available');
            } else {
                this.showError('Failed to load store. Please check your connection and try again.');
            }
        } finally {
            Utils.hideLoading();
        }
    }

    renderStore() {
        // Update page title
        Utils.setPageTitle(this.storeData.business_name);
        document.getElementById('storeTitle').textContent = `${this.storeData.business_name} - WhatsApp Commerce`;
        
        // Update store header
        document.getElementById('storeName').textContent = this.storeData.business_name;
        document.getElementById('storeDescription').textContent = this.storeData.description || '';
        document.getElementById('storeLocation').textContent = this.storeData.location || '';
        
        // Update logo
        if (this.storeData.logo_url) {
            document.getElementById('storeLogo').src = this.storeData.logo_url;
            document.getElementById('storeLogo').classList.remove('hidden');
            document.getElementById('storeLogoPlaceholder').classList.add('hidden');
        }
        
        // Render products
        this.renderProducts();
        
        // Update WhatsApp button
        const whatsappBtn = document.getElementById('whatsappBtn');
        whatsappBtn.addEventListener('click', () => {
            Utils.openWhatsApp(this.storeData.whatsapp_number, 
                encodeURIComponent(`Hi! I'm interested in your products from ${this.storeData.business_name}`));
        });
    }

    renderProducts() {
        const productsGrid = document.getElementById('storeProducts');
        productsGrid.innerHTML = '';
        
        const activeProducts = this.storeData.products.filter(product => product.is_active);
        
        if (activeProducts.length === 0) {
            productsGrid.innerHTML = '<p class="no-products">No products available at the moment.</p>';
            return;
        }
        
        activeProducts.forEach(product => {
            const productElement = document.createElement('div');
            productElement.className = 'product-card';
            productElement.innerHTML = `
                <div class="product-image" onclick="store.showProductModal('${product.id}')">
                    ${product.image_url ? 
                        `<img src="${Utils.getImageUrl(product.image_url)}" alt="${product.name}" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';">
                         <div class="image-placeholder" style="display: none;">📦</div>` : 
                        '<div class="image-placeholder">📦</div>'
                    }
                </div>
                <div class="product-info">
                    <h3 onclick="store.showProductModal('${product.id}')">${product.name}</h3>
                    <p class="product-description">${product.description || ''}</p>
                    <div class="product-footer">
                        <span class="product-price">${Utils.formatCurrency(product.price)}</span>
                        <button onclick="store.addToCart('${product.id}')" class="btn-primary" ${product.stock_quantity === 0 ? 'disabled' : ''}>
                            ${product.stock_quantity === 0 ? 'Out of Stock' : 'Add to Cart'}
                        </button>
                    </div>
                </div>
            `;
            productsGrid.appendChild(productElement);
        });
    }

    setupEventListeners() {
        // Cart toggle
        document.getElementById('cartToggle').addEventListener('click', () => {
            this.toggleCart();
        });
        
        // Close cart
        document.getElementById('closeCartBtn').addEventListener('click', () => {
            this.hideCart();
        });
        
        // Order via WhatsApp
        document.getElementById('orderViaWhatsAppBtn').addEventListener('click', () => {
            this.orderViaWhatsApp();
        });
        
        // Product modal controls
        document.getElementById('decreaseQty').addEventListener('click', () => {
            this.changeQuantity(-1);
        });
        
        document.getElementById('increaseQty').addEventListener('click', () => {
            this.changeQuantity(1);
        });
        
        document.getElementById('addToCartBtn').addEventListener('click', () => {
            this.addToCartFromModal();
        });
        
        // Modal close
        document.querySelectorAll('.modal-close').forEach(btn => {
            btn.addEventListener('click', () => {
                this.closeProductModal();
            });
        });
    }

    showProductModal(productId) {
        const product = this.storeData.products.find(p => p.id === productId);
        if (!product) return;
        
        this.selectedProduct = product;
        
        // Update modal content
        document.getElementById('modalProductName').textContent = product.name;
        document.getElementById('modalProductDescription').textContent = product.description || '';
        document.getElementById('modalProductPrice').textContent = product.price;
        
        // Update image
        const modalImage = document.getElementById('modalProductImage');
        if (product.image_url) {
            modalImage.src = Utils.getImageUrl(product.image_url);
            modalImage.style.display = 'block';
            modalImage.onerror = function() {
                this.style.display = 'none';
            };
        } else {
            modalImage.style.display = 'none';
        }
        
        // Reset quantity
        document.getElementById('productQuantity').value = 1;
        
        // Show modal
        document.getElementById('productModal').classList.remove('hidden');
    }

    closeProductModal() {
        document.getElementById('productModal').classList.add('hidden');
        this.selectedProduct = null;
    }

    changeQuantity(delta) {
        const quantityInput = document.getElementById('productQuantity');
        const currentQty = parseInt(quantityInput.value);
        const newQty = Math.max(1, currentQty + delta);
        
        if (this.selectedProduct && newQty <= this.selectedProduct.stock_quantity) {
            quantityInput.value = newQty;
        }
    }

    addToCart(productId, quantity = 1) {
        const product = this.storeData.products.find(p => p.id === productId);
        if (!product) return;
        
        // Check if product already in cart
        const existingItem = this.cart.find(item => item.id === productId);
        
        if (existingItem) {
            existingItem.quantity += quantity;
            existingItem.total = existingItem.quantity * existingItem.price;
        } else {
            this.cart.push({
                id: product.id,
                name: product.name,
                price: product.price,
                quantity: quantity,
                total: product.price * quantity
            });
        }
        
        this.updateCartUI();
        this.showCartToggle();
    }

    addToCartFromModal() {
        if (!this.selectedProduct) return;
        
        const quantity = parseInt(document.getElementById('productQuantity').value);
        this.addToCart(this.selectedProduct.id, quantity);
        this.closeProductModal();
    }

    removeFromCart(productId) {
        this.cart = this.cart.filter(item => item.id !== productId);
        this.updateCartUI();
        
        if (this.cart.length === 0) {
            this.hideCart();
            this.hideCartToggle();
        }
    }

    updateCartUI() {
        const cartItems = document.getElementById('cartItems');
        const cartTotal = document.getElementById('cartTotal');
        const cartCount = document.getElementById('cartCount');
        
        // Update cart items
        cartItems.innerHTML = '';
        let total = 0;
        
        this.cart.forEach(item => {
            total += item.total;
            
            const itemElement = document.createElement('div');
            itemElement.className = 'cart-item';
            itemElement.innerHTML = `
                <div class="cart-item-info">
                    <h4>${item.name}</h4>
                    <p>${Utils.formatCurrency(item.price)} x ${item.quantity}</p>
                </div>
                <div class="cart-item-actions">
                    <span class="cart-item-total">${Utils.formatCurrency(item.total)}</span>
                    <button onclick="store.removeFromCart('${item.id}')" class="btn-remove">×</button>
                </div>
            `;
            cartItems.appendChild(itemElement);
        });
        
        // Update totals
        cartTotal.textContent = total.toLocaleString();
        cartCount.textContent = this.cart.reduce((sum, item) => sum + item.quantity, 0);
    }

    showCartToggle() {
        document.getElementById('cartToggle').classList.remove('hidden');
    }

    hideCartToggle() {
        document.getElementById('cartToggle').classList.add('hidden');
    }

    toggleCart() {
        const cart = document.getElementById('cart');
        cart.classList.toggle('hidden');
    }

    showCart() {
        document.getElementById('cart').classList.remove('hidden');
    }

    hideCart() {
        document.getElementById('cart').classList.add('hidden');
    }

    orderViaWhatsApp() {
        if (this.cart.length === 0) {
            alert('Your cart is empty');
            return;
        }
        
        const total = this.cart.reduce((sum, item) => sum + item.total, 0);
        const message = Utils.generateWhatsAppMessage(
            this.storeData.business_name,
            this.cart,
            total
        );
        
        Utils.openWhatsApp(this.storeData.whatsapp_number, message);
    }

    showError(message) {
        Utils.hideLoading();
        document.getElementById('errorMessage').classList.remove('hidden');
        document.querySelector('.store-container').classList.add('hidden');
    }
}

// Global functions for HTML onclick events
function closeProductModal() {
    store.closeProductModal();
}

// Initialize store when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.store = new Store();
});