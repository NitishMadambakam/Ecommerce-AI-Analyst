USE ecommerce_db;

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100) DEFAULT 'India',
    registration_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS sellers (
    seller_id INT AUTO_INCREMENT PRIMARY KEY,
    seller_name VARCHAR(150) NOT NULL,
    city VARCHAR(100),
    state VARCHAR(100),
    registration_date DATE NOT NULL,
    rating DECIMAL(3,2),
    
    CHECK (rating BETWEEN 0 AND 5)
);

CREATE TABLE IF NOT EXISTS products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category_id INT NOT NULL,
    seller_id INT NOT NULL,
    unit_price DECIMAL(12,2) NOT NULL,
    cost_price DECIMAL(12,2) NOT NULL,
    created_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,

    FOREIGN KEY (category_id)
        REFERENCES categories(category_id),

    FOREIGN KEY (seller_id)
        REFERENCES sellers(seller_id),

    CHECK (unit_price >= 0),
    CHECK (cost_price >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date DATETIME NOT NULL,

    order_status ENUM(
        'Pending',
        'Confirmed',
        'Shipped',
        'Delivered',
        'Cancelled'
    ) DEFAULT 'Pending',

    shipping_city VARCHAR(100),
    shipping_state VARCHAR(100),
    shipping_cost DECIMAL(10,2) DEFAULT 0,
    delivery_date DATETIME,

    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),

    CHECK (shipping_cost >= 0),

    INDEX idx_order_date (order_date),
    INDEX idx_order_status (order_status)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(12,2) NOT NULL,
    cost_price DECIMAL(12,2) NOT NULL,
    discount_percent DECIMAL(5,2) DEFAULT 0,

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id),

    FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    CHECK (quantity > 0),
    CHECK (unit_price >= 0),
    CHECK (cost_price >= 0),
    CHECK (discount_percent BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    payment_date DATETIME NOT NULL,
    amount DECIMAL(12,2) NOT NULL,

    payment_method ENUM(
        'UPI',
        'Credit Card',
        'Debit Card',
        'Net Banking',
        'Cash on Delivery',
        'Wallet'
    ) NOT NULL,

    payment_status ENUM(
        'Success',
        'Failed',
        'Pending',
        'Refunded'
    ) NOT NULL,

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id),

    CHECK (amount >= 0),

    INDEX idx_payment_date (payment_date)
);

CREATE TABLE IF NOT EXISTS returns (
    return_id INT AUTO_INCREMENT PRIMARY KEY,
    order_item_id INT NOT NULL,
    return_date DATETIME NOT NULL,
    return_quantity INT NOT NULL,
    return_reason VARCHAR(255),
    refund_amount DECIMAL(12,2) DEFAULT 0,

    return_status ENUM(
        'Requested',
        'Approved',
        'Rejected',
        'Completed'
    ) DEFAULT 'Requested',

    FOREIGN KEY (order_item_id)
        REFERENCES order_items(order_item_id),

    CHECK (return_quantity > 0),
    CHECK (refund_amount >= 0),

    INDEX idx_return_date (return_date)
);

CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id INT AUTO_INCREMENT PRIMARY KEY,
    warehouse_name VARCHAR(150) NOT NULL,
    city VARCHAR(100),
    state VARCHAR(100),
    capacity INT NOT NULL,

    CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS inventory (
    inventory_id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    warehouse_id INT NOT NULL,
    stock_quantity INT DEFAULT 0,
    reorder_level INT DEFAULT 10,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    FOREIGN KEY (warehouse_id)
        REFERENCES warehouses(warehouse_id),

    UNIQUE (product_id, warehouse_id),

    CHECK (stock_quantity >= 0),
    CHECK (reorder_level >= 0)
);