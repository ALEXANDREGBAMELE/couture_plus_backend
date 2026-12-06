BEGIN;

CREATE TABLE IF NOT EXISTS users (
    id uuid PRIMARY KEY,
    email varchar(320) NOT NULL,
    password_hash varchar(255) NOT NULL,
    created_at timestamp NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email);

ALTER TABLE clients ADD COLUMN IF NOT EXISTS email varchar;
ALTER TABLE clients ADD COLUMN IF NOT EXISTS user_id uuid REFERENCES users(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS ix_clients_user_id ON clients (user_id);

ALTER TABLE orders ADD COLUMN IF NOT EXISTS user_id uuid REFERENCES users(id) ON DELETE CASCADE;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS updated_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS deleted_at timestamp;
CREATE INDEX IF NOT EXISTS ix_orders_user_id ON orders (user_id);

ALTER TABLE order_items ADD COLUMN IF NOT EXISTS status varchar(20) NOT NULL DEFAULT 'new';
ALTER TABLE order_items ADD COLUMN IF NOT EXISTS delivery_date timestamp;

COMMIT;
