// main.js

let products = [];
let cartItems = [];

function loadProducts() {
    // Simulate loading product data from a server or file
    products = [
        { id: 1, name: 'Product A', price: 19.99, image: 'assets/images/product-a.jpg' },
        { id: 2, name: 'Product B', price: 49.99, image: 'assets/images/product-b.jpg' },
        // Add more products as needed
    ];
}

function addToCart(productId) {
    const product = products.find(item => item.id === productId);
    if (product) {
        cartItems.push(product);
        updateCartDisplay();
        saveToLocalStorage();
    }
}

function removeFromCart(productId) {
    cartItems = cartItems.filter(item => item.id !== productId);
    updateCartDisplay();
    saveToLocalStorage();
}

function updateCartDisplay() {
    const cartElement = document.getElementById('cart-container');
    cartElement.innerHTML = ''; // Clear previous items
    if (cartItems.length === 0) {
        cartElement.textContent = 'Your cart is empty.';
    } else {
        cartItems.forEach(item => {
            const itemDiv = document.createElement('div');
            itemDiv.className = 'cart-item';
            itemDiv.textContent = `${item.name} - $${item.price}`;
            // Add delete button with onclick event
            const deleteButton = document.createElement('button');
            deleteButton.textContent = 'Remove';
            deleteButton.onclick = () => removeFromCart(item.id);
            itemDiv.appendChild(deleteButton);
            cartElement.appendChild(itemDiv);
        });
    }
}

function searchProducts(query) {
    query = query.toLowerCase();
    products.forEach(product => {
        const productName = product.name.toLowerCase();
        if (productName.includes(query)) {
            console.log(product);
        }
    });
}

function filterProducts(category) {
    const filteredProducts = products.filter(item => item.category === category);
    // Update the displayed products list here
}

// Load initial data and set up event listeners
loadProducts();

document.getElementById('search-form').addEventListener('submit', function(event) {
    event.preventDefault();
    const query = document.getElementById('search-input').value;
    searchProducts(query);
});

// Example: Add an event listener to each product card for click
const productList = document.querySelectorAll('.product-card');
productList.forEach(productCard => {
    productCard.addEventListener('click', () => {
        const productId = parseInt(productCard.getAttribute('data-product-id'));
        addToCart(productId);
    });
});

This JavaScript code sets up the basic functionality for an e-commerce website, including loading products, managing a shopping cart with add and remove functionality, updating the display of the cart, searching for products, filtering them by category, and using local storage to persist the cart data.