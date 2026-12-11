-- Add password hashes for login. Existing users must set a password with set_password.py.
BEGIN;

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS password_hash text;

COMMIT;
