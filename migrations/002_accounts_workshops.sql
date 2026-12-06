BEGIN;

ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS google_sub varchar(255);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub);

CREATE TABLE IF NOT EXISTS workshops (
    id uuid PRIMARY KEY,
    owner_user_id uuid NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    name varchar(160) NOT NULL,
    owner_name varchar(160) NOT NULL,
    phone varchar(40) NOT NULL,
    country varchar(80) NOT NULL,
    city varchar(100) NOT NULL,
    currency varchar(3) NOT NULL DEFAULT 'XOF',
    created_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_workshops_owner_user_id ON workshops (owner_user_id);

COMMIT;
