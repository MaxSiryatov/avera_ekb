const tg = window.Telegram.WebApp;
const API_BASE = '/api';

let currentUser = null;
let currentCalculation = null;
let currentOrder = null;
let allOrders = [];
let pendingOrderData = null;
let currentAdminOrder = null;

async function init() {
    tg.ready();
    tg.expand();
    
    const initData = tg.initData;
    if (initData) {
        try {
            const response = await fetch(`${API_BASE}/auth/telegram`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ initData })
            });
            if (response.ok) {
                currentUser = await response.json();
            }
        } catch (error) {
            console.error('Auth error:', error);
        }
    }
    
    if (!currentUser) {
        currentUser = { user_id: 1, role: 'client' };
    }
    
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('main').classList.remove('hidden');
    
    setupTabs();
    setupCalculator();
    setupOrderDetail();
    setupCreateOrderModal();
    
    updateUserInfo();
}

function updateUserInfo() {
    const userInfo = document.getElementById('user-info');
    const user = tg.initDataUnsafe?.user;
    if (user) {
        const name = [user.first_name, user.last_name].filter(Boolean).join(' ');
        userInfo.textContent = `${name} (@${user.username || 'user'})`;
    } else {
        userInfo.textContent = 'Гость';
    }
    
    const profileInfo = document.getElementById('profile-info');
    if (user) {
        profileInfo.innerHTML = `
            <p class="mb-2"><strong>ID:</strong> ${user.id}</p>
            <p class="mb-2"><strong>Имя:</strong> ${user.first_name} ${user.last_name || ''}</p>
            <p class="mb-2"><strong>Username:</strong> @${user.username || 'не указан'}</p>
            <p class="mb-2"><strong>Язык:</strong> ${user.language_code || 'не указан'}</p>
        `;
    } else {
        profileInfo.innerHTML = '<p>Информация о пользователе недоступна</p>';
    }

    checkAdminRole();
}

function checkAdminRole() {
    const adminContainer = document.querySelector('.admin-tab-container');

    if (currentUser && currentUser.role === 'admin') {
        if (adminContainer) {
            adminContainer.style.display = 'block';
        }
    } else {
        if (adminContainer) {
            adminContainer.style.display = 'none';
        }
    }
}

// Tabs
function setupTabs() {
    const tabs = document.querySelectorAll('.tab');    const contents = document.querySelectorAll('.tab-content');
    
    // Restore active tab from sessionStorage
    const savedTab = sessionStorage.getItem('activeTab') || 'home';
    
    // Set initial active tab
    tabs.forEach(t => t.classList.remove('active'));
    contents.forEach(c => c.classList.add('hidden'));
    
    const initialTab = document.querySelector(`[data-tab="${savedTab}"]`);
    const initialContent = document.getElementById(`${savedTab}-tab`);
    if (initialTab && initialContent) {
        initialTab.classList.add('active');
        initialContent.classList.remove('hidden');
        
        // Load data for initial tab
        if (savedTab === 'orders') {
            loadOrders();
        } else if (savedTab === 'admin') {
            loadAdminOrders();
            loadAdminStats();
        } else if (savedTab === 'home') {
            loadServices();
            loadGallery();
        }
    }
    
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const tabName = tab.dataset.tab;
            
            // Save to session storage
            sessionStorage.setItem('activeTab', tabName);
            
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            contents.forEach(content => {
                content.classList.add('hidden');
                if (content.id === `${tabName}-tab`) {
                    content.classList.remove('hidden');
                }
            });
            
            if (tabName === 'orders') {
                loadOrders();
            } else if (tabName === 'admin') {
                loadAdminOrders();
                loadAdminStats();
            } else if (tabName === 'home') {
                loadServices();
                loadGallery();
            }
        });
    });
}

// Calculator
function setupCalculator() {
    document.getElementById('calculate-btn').addEventListener('click', calculate);
    document.getElementById('new-order-btn').addEventListener('click', showCreateOrderModal);
    document.getElementById('add-to-existing-btn').addEventListener('click', showDraftOrders);
    document.getElementById('cancel-add-to-order').addEventListener('click', () => {
        document.getElementById('draft-orders-list').classList.add('hidden');
        document.getElementById('calculation-result').classList.remove('hidden');
    });
}

async function calculate() {
    const data = {
        product_type: document.getElementById('product-type').value,
        width: parseFloat(document.getElementById('width').value),
        height: parseFloat(document.getElementById('height').value),
        material: document.getElementById('material').value,
        print_type: document.getElementById('print-type').value,
        backlight: document.getElementById('backlight').value,
        mounting: document.getElementById('mounting').checked,
        quantity: parseInt(document.getElementById('quantity').value)
    };
    
    try {
        const response = await fetch(`${API_BASE}/calculations/calculate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            currentCalculation = await response.json();
            showResult(currentCalculation);
        } else {
            tg.showAlert('Ошибка расчета');
        }
    } catch (error) {
        console.error('Calculation error:', error);
        tg.showAlert('Ошибка соединения с сервером');
    }
}

function showResult(result) {
    const resultDiv = document.getElementById('calculation-result');
    const details = document.getElementById('result-details');
    const price = document.getElementById('result-price');
    
    details.textContent = result.details;
    price.textContent = `${result.total.toLocaleString('ru-RU')} ₽`;
    
    resultDiv.classList.remove('hidden');
    tg.HapticFeedback.impactOccurred('light');
    
    checkDraftOrders();
}

async function checkDraftOrders() {
    try {
        const response = await fetch(`${API_BASE}/orders/?user_id=${currentUser.user_id}&status=draft`);
        if (response.ok) {
            const orders = await response.json();
            const addToExistingBtn = document.getElementById('add-to-existing-btn');
            if (orders.length > 0) {
                addToExistingBtn.classList.remove('hidden');
            } else {
                addToExistingBtn.classList.add('hidden');
            }
        }
    } catch (error) {
        console.error('Check draft orders error:', error);
    }
}

// Create Order Modal
function setupCreateOrderModal() {
    document.getElementById('cancel-create-order').addEventListener('click', hideCreateOrderModal);
    document.getElementById('confirm-create-order').addEventListener('click', confirmCreateOrder);
}

function showCreateOrderModal() {
    if (!currentCalculation) return;
    
    pendingOrderData = {
        items: [{
            product_type: currentCalculation.product_type,
            width: currentCalculation.width,
            height: currentCalculation.height,
            thickness: currentCalculation.thickness,
            material: currentCalculation.material,
            print_type: currentCalculation.print_type,
            backlight: currentCalculation.backlight,
            mounting: currentCalculation.mounting,
            quantity: currentCalculation.quantity,
            price: currentCalculation.subtotal
        }]
    };
    
    document.getElementById('new-order-items-preview').innerHTML = `
        <p>• ${translateProductType(currentCalculation.product_type)} ${currentCalculation.width}x${currentCalculation.height} см</p>
        <p>• Количество: ${currentCalculation.quantity}</p>
        <p>• Итого: ${currentCalculation.total.toLocaleString('ru-RU')} ₽</p>
    `;
    
    document.getElementById('new-order-comment').value = '';
    document.getElementById('new-order-address').value = '';
    document.getElementById('new-order-files').value = '';
    
    document.getElementById('calculation-result').classList.add('hidden');
    document.getElementById('create-order-modal').classList.remove('hidden');
}

function hideCreateOrderModal() {
    document.getElementById('create-order-modal').classList.add('hidden');
    pendingOrderData = null;
}

async function confirmCreateOrder() {
    const comment = document.getElementById('new-order-comment').value;
    const deliveryAddress = document.getElementById('new-order-address').value;
    const fileInput = document.getElementById('new-order-files');
    const files = fileInput.files;
    
    const formData = new FormData();
    formData.append('user_id', currentUser.user_id);
    formData.append('comment', comment || '');
    formData.append('delivery_address', deliveryAddress || '');
    formData.append('items', JSON.stringify(pendingOrderData.items));
    
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }
    
    try {
        const response = await fetch(`${API_BASE}/orders/`, {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            tg.showAlert('Заказ создан!');
            hideCreateOrderModal();
            document.querySelector('[data-tab="orders"]').click();
        } else {
            const error = await response.json();
            tg.showAlert(error.detail || 'Ошибка создания заказа');
        }
    } catch (error) {
        console.error('Create order error:', error);
        tg.showAlert('Ошибка соединения с сервером');
    }
}

async function showDraftOrders() {
    try {
        const response = await fetch(`${API_BASE}/orders/?user_id=${currentUser.user_id}&status=draft`);
        if (response.ok) {
            const orders = await response.json();
            const container = document.getElementById('draft-orders-container');
            
            if (orders.length === 0) {
                container.innerHTML = '<p class="text-gray-500">Нет черновиков заказов</p>';
            } else {
                container.innerHTML = orders.map(order => `
                    <div class="card p-4 cursor-pointer hover:bg-gray-100" onclick="addToOrder(${order.id})">
                        <div class="flex justify-between items-center">
                            <span>Заказ #${order.id}</span>
                            <span class="text-sm text-gray-500">${order.items.length} поз. | ${order.total_amount.toLocaleString('ru-RU')} ₽</span>
                        </div>
                    </div>
                `).join('');
            }
            
            document.getElementById('calculation-result').classList.add('hidden');
            document.getElementById('draft-orders-list').classList.remove('hidden');
        }
    } catch (error) {
        console.error('Get draft orders error:', error);
    }
}

async function addToOrder(orderId) {
    if (!currentCalculation) return;
    
    const itemData = {
        product_type: currentCalculation.product_type,
        width: currentCalculation.width,
        height: currentCalculation.height,
        thickness: currentCalculation.thickness,
        material: currentCalculation.material,
        print_type: currentCalculation.print_type,
        backlight: currentCalculation.backlight,
        mounting: currentCalculation.mounting,
        quantity: currentCalculation.quantity,
        price: currentCalculation.subtotal
    };
    
    try {
        const response = await fetch(`${API_BASE}/orders/${orderId}/items?user_id=${currentUser.user_id}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(itemData)
        });
        
        if (response.ok) {
            tg.showAlert('Товар добавлен в заказ!');
            document.getElementById('draft-orders-list').classList.add('hidden');
            document.getElementById('calculation-result').classList.add('hidden');
            document.querySelector('[data-tab="orders"]').click();
        } else {
            const error = await response.json();
            tg.showAlert(error.detail || 'Ошибка добавления товара');
        }
    } catch (error) {
        console.error('Add to order error:', error);
        tg.showAlert('Ошибка соединения с сервером');
    }
}

// Orders
async function loadOrders() {
    const ordersList = document.getElementById('orders-list');
    const statusFilter = document.getElementById('filter-status')?.value || '';
    const sortValue = document.getElementById('sort-orders')?.value || 'created_at-desc';
    const [sortBy, sortOrder] = sortValue.split('-');
    
    let url = `${API_BASE}/orders/?user_id=${currentUser.user_id}&sort_by=${sortBy}&sort_order=${sortOrder}`;
    if (statusFilter) url += `&status=${statusFilter}`;
    
    try {
        const response = await fetch(url);
        
        if (response.ok) {
            allOrders = await response.json();
            
            if (allOrders.length === 0) {
                ordersList.innerHTML = `
                    <div class="card text-center text-gray-500">
                        <p>Заказов пока нет</p>
                        <p class="text-sm">Перейдите в калькулятор для расчета</p>
                    </div>
                `;
                return;
            }
            
            ordersList.innerHTML = allOrders.map(order => `
                <div class="card cursor-pointer" onclick="showOrderDetail(${order.id})">
                    <div class="flex justify-between items-center mb-2">
                        <span class="font-semibold">Заказ #${order.id}</span>
                        <span class="status-badge ${getStatusClass(order.status)}">${translateStatus(order.status)}</span>
                    </div>
                    <div class="text-sm text-gray-600 mb-2">
                        ${order.items.length} поз. | ${order.total_amount.toLocaleString('ru-RU')} ₽
                    </div>
                    <div class="text-xs text-gray-500">
                        ${formatDate(order.created_at)}
                    </div>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Load orders error:', error);
        ordersList.innerHTML = `
            <div class="card text-center text-gray-500">
                <p>Ошибка загрузки заказов</p>
            </div>
        `;
    }
}

function showOrderDetail(orderId) {
    currentOrder = allOrders.find(o => o.id === orderId);
    if (!currentOrder) return;
    
    document.getElementById('orders-list').classList.add('hidden');
    document.getElementById('order-detail-view').classList.remove('hidden');
    
    document.getElementById('detail-id').textContent = currentOrder.id;
    document.getElementById('detail-status').textContent = translateStatus(currentOrder.status);
    document.getElementById('detail-status').className = `status-badge ${getStatusClass(currentOrder.status)}`;
    
    const itemsContainer = document.getElementById('detail-items');
    itemsContainer.innerHTML = currentOrder.items.map((item, index) => `
        <div class="border-b pb-3 mb-3 last:border-0">
            <p class="font-semibold">${index + 1}. ${translateProductType(item.product_type)}</p>
            <p class="text-sm text-gray-600">${item.width}x${item.height} см, ${translateMaterial(item.material)}</p>
            <p class="text-sm text-gray-600">${translatePrintType(item.print_type)}, ${translateBacklight(item.backlight)}</p>
            <p class="text-sm">Количество: ${item.quantity} | ${(item.price * item.quantity).toLocaleString('ru-RU')} ₽</p>
        </div>
    `).join('');
    
    document.getElementById('detail-total').textContent = `${currentOrder.total_amount.toLocaleString('ru-RU')} ₽`;
    document.getElementById('detail-comment').textContent = currentOrder.comment || 'Нет';
    document.getElementById('detail-address').textContent = currentOrder.delivery_address || 'Не указан';
    document.getElementById('detail-created').textContent = formatDate(currentOrder.created_at);
    
    const filesContainer = document.getElementById('detail-files');
    if (currentOrder.files && currentOrder.files.length > 0) {
        filesContainer.innerHTML = currentOrder.files.map(file => `
            <div class="flex justify-between items-center bg-gray-100 p-2 rounded">
                <span class="text-sm">📄 ${file.filename}</span>
                <a href="${file.url}" target="_blank" class="text-blue-500 text-sm">Скачать</a>
            </div>
        `).join('');
    } else {
        filesContainer.innerHTML = '<p class="text-sm text-gray-500">Файлы не загружены</p>';
    }
    
    const historyContainer = document.getElementById('status-history');
    if (currentOrder.status_history && currentOrder.status_history.length > 0) {
        historyContainer.innerHTML = currentOrder.status_history.map(h => `
            <div class="timeline-item">
                <p class="text-sm font-semibold">${translateStatus(h.new_status)}</p>
                <p class="text-xs text-gray-500">${formatDate(h.created_at)}</p>
                ${h.comment ? `<p class="text-xs text-gray-600">${h.comment}</p>` : ''}
            </div>
        `).join('');
    } else {
        historyContainer.innerHTML = '<p class="text-sm text-gray-500">История пуста</p>';
    }
    
    const isDraft = currentOrder.status === 'draft';
    console.log('Order status:', currentOrder.status, 'isDraft:', isDraft);
    
    const submitBtn = document.getElementById('submit-order-btn');
    const deleteBtn = document.getElementById('delete-order-btn');
    
    console.log('Submit btn:', submitBtn, 'Delete btn:', deleteBtn);
    
    submitBtn.classList.toggle('hidden', !isDraft);
    deleteBtn.classList.toggle('hidden', !(isDraft || currentOrder.status === 'cancelled'));
    
    console.log('After toggle - Submit hidden:', submitBtn.classList.contains('hidden'), 'Delete hidden:', deleteBtn.classList.contains('hidden'));
}

function setupOrderDetail() {
    document.getElementById('back-to-orders').addEventListener('click', () => {
        document.getElementById('order-detail-view').classList.add('hidden');
        document.getElementById('orders-list').classList.remove('hidden');
    });
    
    document.getElementById('submit-order-btn').addEventListener('click', submitOrder);
    document.getElementById('delete-order-btn').addEventListener('click', deleteOrder);
    
    document.getElementById('file-upload').addEventListener('change', uploadFile);
}

async function submitOrder() {
    if (!currentOrder) return;
    
    tg.showConfirm('Отправить заказ на подтверждение?', async (confirmed) => {
        if (confirmed) {
            try {
                const response = await fetch(`${API_BASE}/orders/${currentOrder.id}/submit?user_id=${currentUser.user_id}`, {
                    method: 'POST'
                });
                
                if (response.ok) {
                    currentOrder = await response.json();
                    tg.showAlert('Заказ отправлен!');
                    showOrderDetail(currentOrder.id);
                    loadOrders();
                } else {
                    const error = await response.json();
                    tg.showAlert(error.detail || 'Ошибка отправки заказа');
                }
            } catch (error) {
                console.error('Submit order error:', error);
                tg.showAlert('Ошибка соединения с сервером');
            }
        }
    });
}

async function deleteOrder() {
    if (!currentOrder) return;
    
    console.log('Deleting order:', currentOrder.id);
    
    tg.showConfirm('Удалить заказ?', async (confirmed) => {
        if (confirmed) {
            try {
                const url = `${API_BASE}/orders/${currentOrder.id}?user_id=${currentUser.user_id}`;
                console.log('DELETE request to:', url);
                
                const response = await fetch(url, {
                    method: 'DELETE'
                });
                
                console.log('Response status:', response.status);
                
                if (response.ok) {
                    tg.showAlert('Заказ удален');
                    document.getElementById('order-detail-view').classList.add('hidden');
                    document.getElementById('orders-list').classList.remove('hidden');
                    loadOrders();
                } else {
                    const error = await response.json();
                    console.error('Delete error:', error);
                    tg.showAlert(error.detail || 'Ошибка удаления заказа');
                }
            } catch (error) {
                console.error('Delete order error:', error);
                tg.showAlert('Ошибка соединения с сервером');
            }
        }
    });
}

async function uploadFile(event) {
    const file = event.target.files[0];
    if (!file || !currentOrder) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/orders/${currentOrder.id}/files?user_id=${currentUser.user_id}`, {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            const result = await response.json();
            tg.showAlert(`Файл загружен: ${result.filename}`);
            
            const orderResponse = await fetch(`${API_BASE}/orders/${currentOrder.id}?user_id=${currentUser.user_id}`);
            if (orderResponse.ok) {
                currentOrder = await orderResponse.json();
                showOrderDetail(currentOrder.id);
            }
        } else {
            const error = await response.json();
            tg.showAlert(error.detail || 'Ошибка загрузки файла');
        }
    } catch (error) {
        console.error('Upload file error:', error);
        tg.showAlert('Ошибка соединения с сервером');
    }
    
    event.target.value = '';
}

// Home Page Functions
async function loadServices() {
    // Services are now static HTML in index.html
    // No need to fetch from API
}

async function loadGallery() {
    const container = document.getElementById('gallery-list');

    // ========================================
    // ДОБАВЬТЕ ФОТО ГАЛЕРЕИ ЗДЕСЬ:
    // Просто добавьте имена файлов в массив
    // ========================================
    const galleryImages = [
        { url: '/images/gallery/1.jpg', caption: '' },
        { url: '/images/gallery/2.jpg', caption: '' },
        { url: '/images/gallery/3.jpg', caption: '' }
    ];

    // Если есть фото - показываем их
    if (galleryImages.length > 0) {
        container.innerHTML = galleryImages.map(img => `
            <div class="gallery-item" onclick="showImageModal('${img.url}', '${img.caption}')">
                <img src="${img.url}" alt="${img.caption}" onerror="this.style.display='none'">
                <div class="overlay">
                    <p>${img.caption}</p>
                </div>
            </div>
        `).join('');
    } else {
        // Показываем placeholder или заглушку
        const placeholderImage = '/images/gallery/placeholder.svg';
        container.innerHTML = `
            <div class="gallery-item" onclick="showImageModal('${placeholderImage}', 'Скоро здесь будут наши работы')">
                <img src="${placeholderImage}" alt="Галерея скоро будет наполнена">
                <div class="overlay">
                    <p>Скоро здесь будут наши работы</p>
                </div>
            </div>
        `;
    }
}

function showImageModal(imageUrl, caption) {
    const modal = document.createElement('div');
    modal.className = 'image-modal';
    modal.innerHTML = `
        <div class="relative">
            <button onclick="this.closest('.image-modal').remove()" class="close-btn">✕</button>
            <img src="${imageUrl}" alt="${caption}">
            <p class="text-white text-center mt-4">${caption}</p>
        </div>
    `;
    document.body.appendChild(modal);
}

// Admin Panel Functions
async function loadAdminOrders() {
    const container = document.getElementById('admin-orders-list');
    const status = document.getElementById('admin-filter-status')?.value || '';
    const search = document.getElementById('admin-search')?.value || '';
    const sortBy = document.getElementById('admin-sort-by')?.value || 'created_at';
    const sortOrder = document.getElementById('admin-sort-order')?.value || 'desc';
    
    let url = `${API_BASE}/admin/orders?sort_by=${sortBy}&sort_order=${sortOrder}`;
    if (status) url += `&status=${status}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    
    try {
        const response = await fetch(url);
        if (response.ok) {
            const orders = await response.json();
            
            if (orders.length === 0) {
                container.innerHTML = '<div class="card text-center text-gray-500"><p>Заказов не найдено</p></div>';
                return;
            }
            
            container.innerHTML = orders.map(order => `
                <div class="card cursor-pointer hover:bg-gray-50" onclick="showAdminOrderDetail(${order.id})">
                    <div class="flex justify-between items-center mb-2">
                        <span class="font-semibold">Заказ #${order.id}</span>
                        <span class="status-badge ${getStatusClass(order.status)}">${translateStatus(order.status)}</span>
                    </div>
                    <div class="text-sm text-gray-600">
                        <p>Клиент: ${order.user.first_name} ${order.user.username !== 'N/A' ? '(@' + order.user.username + ')' : ''}</p>
                        <p>Товаров: ${order.items_count} | Сумма: ${order.total_amount.toLocaleString('ru-RU')} ₽</p>
                        <p class="text-xs text-gray-500">${formatDate(order.created_at)}</p>
                    </div>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Load admin orders error:', error);
        container.innerHTML = '<div class="card text-center text-gray-500"><p>Ошибка загрузки</p></div>';
    }
}

async function loadAdminStats() {
    try {
        const response = await fetch(`${API_BASE}/admin/stats`);
        if (response.ok) {
            const stats = await response.json();
            document.getElementById('stat-total-orders').textContent = stats.total_orders;
            document.getElementById('stat-total-revenue').textContent = `${stats.total_revenue.toLocaleString('ru-RU')} ₽`;
            document.getElementById('stat-recent-orders').textContent = stats.recent_orders;
            document.getElementById('stat-in-production').textContent = stats.orders_by_status.in_production || 0;
        }
    } catch (error) {
        console.error('Load stats error:', error);
    }
}

async function showAdminOrderDetail(orderId) {
    try {
        const response = await fetch(`${API_BASE}/admin/orders/${orderId}`);
        if (response.ok) {
            currentAdminOrder = await response.json();
            
            document.getElementById('admin-detail-id').textContent = currentAdminOrder.id;
            document.getElementById('admin-detail-client').textContent = 
                `${currentAdminOrder.user.first_name} ${currentAdminOrder.user.username !== 'N/A' ? '(' + currentAdminOrder.user.username + ')' : ''}`;
            document.getElementById('admin-detail-tg-id').textContent = currentAdminOrder.user.telegram_id;
            document.getElementById('admin-detail-status').value = currentAdminOrder.status;
            document.getElementById('admin-manager-comment').value = currentAdminOrder.manager_comment || '';
            document.getElementById('admin-detail-comment').textContent = currentAdminOrder.comment || 'Нет';
            document.getElementById('admin-detail-address').textContent = currentAdminOrder.delivery_address || 'Не указан';
            document.getElementById('admin-detail-total').textContent = `${currentAdminOrder.total_amount.toLocaleString('ru-RU')} ₽`;
            document.getElementById('admin-detail-created').textContent = formatDate(currentAdminOrder.created_at);
            
            document.getElementById('admin-detail-items').innerHTML = currentAdminOrder.items.map(item => `
                <div class="bg-gray-50 p-3 rounded text-sm">
                    <p class="font-semibold">${translateProductType(item.product_type)} ${item.width}x${item.height} см</p>
                    <p>Количество: ${item.quantity} | ${(item.price * item.quantity).toLocaleString('ru-RU')} ₽</p>
                </div>
            `).join('');
            
            document.getElementById('admin-status-history').innerHTML = currentAdminOrder.status_history.map(h => `
                <div class="flex items-start gap-2 text-sm">
                    <span class="text-gray-500">${formatDate(h.created_at)}</span>
                    <span>${translateStatus(h.old_status || '—')} → <strong>${translateStatus(h.new_status)}</strong></span>
                    ${h.comment ? `<span class="text-gray-600">(${h.comment})</span>` : ''}
                </div>
            `).join('');
            
            document.getElementById('admin-order-modal').classList.remove('hidden');
        }
    } catch (error) {
        console.error('Show admin order detail error:', error);
        tg.showAlert('Ошибка загрузки деталей заказа');
    }
}

function closeAdminOrderModal() {
    document.getElementById('admin-order-modal').classList.add('hidden');
    currentAdminOrder = null;
}

async function updateOrderStatus() {
    if (!currentAdminOrder) return;
    
    const newStatus = document.getElementById('admin-detail-status').value;
    const comment = document.getElementById('admin-status-comment').value;
    
    tg.showConfirm(`Изменить статус на "${translateStatus(newStatus)}"?`, async (confirmed) => {
        if (confirmed) {
            try {
                const response = await fetch(`${API_BASE}/admin/orders/${currentAdminOrder.id}/status?admin_user_id=1`, {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ status: newStatus, comment: comment || undefined })
                });
                
                if (response.ok) {
                    currentAdminOrder = await response.json();
                    tg.showAlert('Статус обновлен!');
                    showAdminOrderDetail(currentAdminOrder.id);
                    loadAdminOrders();
                    loadAdminStats();
                } else {
                    const error = await response.json();
                    tg.showAlert(error.detail || 'Ошибка обновления статуса');
                }
            } catch (error) {
                console.error('Update status error:', error);
                tg.showAlert('Ошибка соединения');
            }
        }
    });
}

async function updateManagerComment() {
    if (!currentAdminOrder) return;
    
    const comment = document.getElementById('admin-manager-comment').value;
    
    try {
        const response = await fetch(`${API_BASE}/admin/orders/${currentAdminOrder.id}/manager-comment`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ manager_comment: comment })
        });
        
        if (response.ok) {
            currentAdminOrder = await response.json();
            tg.showAlert('Комментарий сохранен!');
        } else {
            const error = await response.json();
            tg.showAlert(error.detail || 'Ошибка сохранения');
        }
    } catch (error) {
        console.error('Update comment error:', error);
        tg.showAlert('Ошибка соединения');
    }
}

// Helpers
function getStatusClass(status) {
    const classes = {
        'draft': 'bg-gray-200 text-gray-700',
        'pending': 'bg-yellow-200 text-yellow-700',
        'in_production': 'bg-blue-200 text-blue-700',
        'ready': 'bg-green-200 text-green-700',
        'installed': 'bg-green-300 text-green-800',
        'cancelled': 'bg-red-200 text-red-700'
    };
    return classes[status] || 'bg-gray-200 text-gray-700';
}

function translateStatus(status) {
    const translations = {
        'draft': 'Черновик',
        'pending': 'Ожидает подтверждения',
        'in_production': 'В производстве',
        'ready': 'Готов',
        'installed': 'Установлен',
        'cancelled': 'Отменен'
    };
    return translations[status] || status;
}

function translateProductType(type) {
    const translations = {
        'sign': 'Вывеска',
        'banner': 'Баннер',
        'lightbox': 'Световой короб',
        'plate': 'Табличка',
        'volumetric_letters': 'Объемные буквы'
    };
    return translations[type] || type;
}

function translateMaterial(material) {
    const translations = {
        'pvc': 'ПВХ',
        'acrylic': 'Акрил',
        'plastic': 'Пластик',
        'composite': 'Композит'
    };
    return translations[material] || material;
}

function translatePrintType(type) {
    const translations = {
        'solvent': 'Сольвентная печать',
        'uv': 'УФ печать',
        'interior': 'Интерьерная печать'
    };
    return translations[type] || type;
}

function translateBacklight(backlight) {
    const translations = {
        'none': 'Без подсветки',
        'led': 'LED подсветка',
        'neon': 'Неон'
    };
    return translations[backlight] || backlight;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('ru-RU') + ' ' + date.toLocaleTimeString('ru-RU', {hour: '2-digit', minute:'2-digit'});
}

// Theme
function setupTheme() {
    const root = document.documentElement;
    
    if (tg.themeParams) {
        root.style.setProperty('--tg-theme-bg-color', tg.themeParams.bg_color || '#ffffff');
        root.style.setProperty('--tg-theme-text-color', tg.themeParams.text_color || '#000000');
        root.style.setProperty('--tg-theme-hint-color', tg.themeParams.hint_color || '#999999');
        root.style.setProperty('--tg-theme-link-color', tg.themeParams.link_color || '#2481cc');
        root.style.setProperty('--tg-theme-button-color', tg.themeParams.button_color || '#2481cc');
        root.style.setProperty('--tg-theme-button-text-color', tg.themeParams.button_text_color || '#ffffff');
        root.style.setProperty('--tg-theme-secondary-bg-color', tg.themeParams.secondary_bg_color || '#f0f0f0');
    }
}

// Run
setupTheme();
init();
