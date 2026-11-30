BUSINESS_METRICS = {

    "total_orders": {
        "name": "Total Orders",
        "synonyms": [
            "total orders",
            "order count",
            "number of orders"
        ],
        "description": "Count of all distinct orders.",
        "formula": "COUNT(DISTINCT orders.order_id)",
        "tables": ["orders"],
        "filters": [],
        "date_column": "orders.order_date"
    },

    "delivered_orders": {
        "name": "Delivered Orders",
        "synonyms": [
            "delivered orders",
            "completed orders",
            "successful orders"
        ],
        "description": "Count of delivered orders.",
        "formula": "COUNT(DISTINCT orders.order_id)",
        "tables": ["orders"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "cancelled_orders": {
        "name": "Cancelled Orders",
        "synonyms": [
            "cancelled orders",
            "canceled orders",
            "order cancellations"
        ],
        "description": "Count of cancelled orders.",
        "formula": "COUNT(DISTINCT orders.order_id)",
        "tables": ["orders"],
        "filters": [
            "orders.order_status = 'Cancelled'"
        ],
        "date_column": "orders.order_date"
    },

    "total_customers": {
        "name": "Total Customers",
        "synonyms": [
            "total customers",
            "customer count",
            "registered customers"
        ],
        "description": "Count of registered customers.",
        "formula": "COUNT(DISTINCT customers.customer_id)",
        "tables": ["customers"],
        "filters": [],
        "date_column": "customers.registration_date"
    },

    "active_customers": {
        "name": "Active Customers",
        "synonyms": [
            "active customers",
            "purchasing customers",
            "buying customers"
        ],
        "description": "Customers with delivered orders.",
        "formula": "COUNT(DISTINCT orders.customer_id)",
        "tables": ["orders"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "total_products": {
        "name": "Total Products",
        "synonyms": [
            "total products",
            "product count",
            "number of products"
        ],
        "description": "Count of all products.",
        "formula": "COUNT(DISTINCT products.product_id)",
        "tables": ["products"],
        "filters": [],
        "date_column": "products.created_date"
    },

    "units_sold": {
        "name": "Units Sold",
        "synonyms": [
            "units sold",
            "quantity sold",
            "items sold",
            "sales volume"
        ],
        "description": "Quantity sold through delivered orders.",
        "formula": "SUM(order_items.quantity)",
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "gross_revenue": {
        "name": "Gross Revenue",
        "synonyms": [
            "gross revenue",
            "gross sales",
            "sales before discounts"
        ],
        "description": "Delivered sales before discounts.",
        "formula": """
            SUM(
                order_items.quantity *
                order_items.unit_price
            )
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "total_discount": {
        "name": "Total Discount",
        "synonyms": [
            "total discount",
            "discount amount",
            "discounts"
        ],
        "description": "Total discounts on delivered sales.",
        "formula": """
            SUM(
                order_items.quantity *
                order_items.unit_price *
                COALESCE(order_items.discount_percent, 0) / 100
            )
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "revenue": {
        "name": "Revenue",
        "synonyms": [
            "revenue",
            "total revenue",
            "sales",
            "total sales",
            "sales amount",
            "sales revenue"
        ],
        "description": "Delivered sales after discounts, before refunds.",
        "formula": """
            SUM(
                order_items.quantity *
                order_items.unit_price *
                (
                    1 -
                    COALESCE(order_items.discount_percent, 0) / 100
                )
            )
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "total_refunds": {
        "name": "Total Refunds",
        "synonyms": [
            "total refunds",
            "refund amount",
            "refunds"
        ],
        "description": "Refund amount from completed returns.",
        "formula": "SUM(returns.refund_amount)",
        "tables": ["returns"],
        "filters": [
            "returns.return_status = 'Completed'"
        ],
        "date_column": "returns.return_date"
    },

    "net_revenue": {
        "name": "Net Revenue",
        "synonyms": [
            "net revenue",
            "net sales",
            "revenue after refunds"
        ],
        "description": "Delivered revenue minus completed refunds.",
        "formula": "Revenue - Total Refunds",
        "tables": [
            "orders",
            "order_items",
            "returns"
        ],
        "filters": [],
        "date_column": "Multiple date columns",
        "notes": (
            "Calculate revenue and refunds separately. "
            "Filter revenue by order_date and refunds by "
            "return_date for the requested reporting period. "
            "Subtract aggregated refunds from aggregated revenue. "
            "Avoid duplicate revenue caused by return joins."
        )
    },

    "cost_of_goods_sold": {
        "name": "Cost of Goods Sold",
        "synonyms": [
            "cost of goods sold",
            "cogs",
            "product cost",
            "total cost"
        ],
        "description": "Cost of delivered products before return adjustments.",
        "formula": """
            SUM(
                order_items.quantity *
                order_items.cost_price
            )
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "gross_profit": {
        "name": "Gross Profit",
        "synonyms": [
            "gross profit",
            "total profit",
            "profit"
        ],
        "description": "Revenue minus product cost before return adjustments.",
        "formula": "Revenue - Cost of Goods Sold",
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "profit_margin": {
        "name": "Profit Margin",
        "synonyms": [
            "profit margin",
            "gross margin",
            "profit percentage",
            "margin percentage"
        ],
        "description": "Gross profit as a percentage of revenue.",
        "formula": """
            Gross Profit /
            NULLIF(Revenue, 0) * 100
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "average_order_value": {
        "name": "Average Order Value",
        "synonyms": [
            "average order value",
            "aov",
            "average purchase value",
            "average order amount"
        ],
        "description": "Average revenue per delivered order.",
        "formula": """
            Revenue /
            NULLIF(COUNT(DISTINCT orders.order_id), 0)
        """,
        "tables": ["orders", "order_items"],
        "filters": [
            "orders.order_status = 'Delivered'"
        ],
        "date_column": "orders.order_date"
    },

    "cancellation_rate": {
        "name": "Cancellation Rate",
        "synonyms": [
            "cancellation rate",
            "cancellation percentage",
            "cancelled order percentage"
        ],
        "description": "Percentage of orders cancelled.",
        "formula": """
            COUNT(
                DISTINCT CASE
                    WHEN orders.order_status = 'Cancelled'
                    THEN orders.order_id
                END
            ) * 100.0 /
            NULLIF(COUNT(DISTINCT orders.order_id), 0)
        """,
        "tables": ["orders"],
        "filters": [],
        "date_column": "orders.order_date"
    },

    "return_rate": {
        "name": "Return Rate",
        "synonyms": [
            "return rate",
            "return percentage",
            "returned units percentage"
        ],
        "description": "Percentage of delivered units subsequently returned.",
        "formula": """
            Completed Returned Units /
            NULLIF(Delivered Units, 0) * 100
        """,
        "tables": [
            "orders",
            "order_items",
            "returns"
        ],
        "filters": [],
        "date_column": "orders.order_date",
        "notes": (
            "Use delivered orders from the requested order period. "
            "Count completed returned quantities associated with "
            "those orders. Aggregate returns separately to avoid "
            "duplicating delivered quantities."
        )
    },

    "total_stock": {
        "name": "Total Stock",
        "synonyms": [
            "total stock",
            "stock quantity",
            "inventory quantity",
            "available stock"
        ],
        "description": "Current available inventory units.",
        "formula": "SUM(inventory.stock_quantity)",
        "tables": ["inventory"],
        "filters": [],
        "date_column": None
    },

    "out_of_stock": {
        "name": "Out of Stock",
        "synonyms": [
            "out of stock",
            "zero stock",
            "stockouts"
        ],
        "description": "Product-warehouse records with zero stock.",
        "formula": "COUNT(DISTINCT inventory.inventory_id)",
        "tables": ["inventory"],
        "filters": [
            "inventory.stock_quantity = 0"
        ],
        "date_column": None
    }

}

BUSINESS_RULES = [

    "All monetary values are in Indian Rupees (INR).",

    "Revenue includes delivered orders only.",

    "Revenue excludes shipping charges.",

    "Revenue is calculated after product discounts.",

    "Use historical unit_price and cost_price from order_items "
    "instead of current prices from products.",

    "Gross revenue is calculated before discounts.",

    "Only completed returns qualify for refunds.",

    "Gross profit and COGS are calculated before return adjustments.",

    "Use COUNT(DISTINCT order_id) when counting orders "
    "after joining order_items.",

    "Avoid duplicate aggregations caused by one-to-many joins.",

    "Aggregate order items, payments and returns separately "
    "when combining metrics from different transaction levels.",

    "Use NULLIF to prevent division-by-zero errors.",

    "Round final monetary and percentage results to two decimal places.",

    "Do not round intermediate calculations unnecessarily.",

    "Use explicit JOIN conditions based on foreign key relationships.",

    "Inventory represents the current stock snapshot, "
    "not historical inventory movements.",

    "Out of stock refers to a product-warehouse combination "
    "unless the user explicitly asks for products with zero "
    "stock across all warehouses.",

    "For date filters on DATETIME columns, use inclusive "
    "start dates and exclusive end dates.",

    "Never invent table names, column names or ENUM values.",

    "Metric formulas containing other metric names are conceptual. "
    "Expand them into valid SQL expressions or CTEs."

]