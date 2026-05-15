// products.js

const productCatalog = [
  {
    id: 1,
    name: 'Smartphone X',
    category: 'Electronics',
    description: 'Latest model smartphone with high performance and advanced features.',
    price: 999.99,
    imageUrls: ['assets/images/product1.jpg', 'assets/images/product2.jpg']
  },
  {
    id: 2,
    name: 'Laptop Pro',
    category: 'Electronics',
    description: 'High-end laptop with powerful processor and excellent display.',
    price: 1499.99,
    imageUrls: ['assets/images/product3.jpg', 'assets/images/product4.jpg']
  },
  {
    id: 3,
    name: 'Dining Table',
    category: 'Furniture',
    description: 'Elegant dining table made of durable wood.',
    price: 299.99,
    imageUrls: ['assets/images/product5.jpg', 'assets/images/product6.jpg']
  }
];

function getAllProducts() {
  return productCatalog;
}

function getProductById(productId) {
  return productCatalog.find(product => product.id === productId);
}

export { productCatalog, getAllProducts, getProductById };