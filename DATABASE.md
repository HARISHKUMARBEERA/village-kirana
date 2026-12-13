# MongoDB collection design

All IDs below are MongoDB ObjectIds. Dates are UTC BSON dates. Store money as integer paise, never floating point. References are application-level; validate them when writing.

## users

`name`, normalized lowercase `email` (unique), `password_hash`, `role` (customer, admin, delivery), `created_at`; future fields: `phone`, `addresses` (embedded entries with recipient, phone, address lines, village, postal code and default flag). Never return password hashes.

## categories

`name`, unique `slug`, optional `description`, `active`, `created_at`, `updated_at`. Products reference categories by `category_id`.

## products

`name`, `description`, `category_id`, `price_paise`, `unit` (for example kg or piece), `image_urls`, `active`, `created_at`, `updated_at`. Index `category_id` and searchable text fields.

## inventory

One record per product: `product_id` (unique), `quantity_available`, `low_stock_threshold`, `updated_at`. Stock changes should use atomic conditional updates; retain an inventory movement ledger when audit requirements are implemented.

## carts

One active cart per customer: `customer_id` (unique), `items` (embedded `product_id`, `quantity`), `updated_at`. Resolve current prices and availability at checkout; do not trust client prices.

## orders

`customer_id`, `items` (product ID, name, unit, quantity and price snapshot), `delivery_address` snapshot, subtotal, delivery fee and total in paise, `payment_method`, `payment_status`, `status`, optional `delivery_partner_id`, `created_at`, `updated_at`. Index customer and creation date, and delivery partner and status. Checkout needs an atomic stock reservation/order workflow, using MongoDB transactions where supported.

These are intended schemas, not yet implemented APIs. Define status transitions, payment reconciliation, retention, and transaction deployment requirements before production.
