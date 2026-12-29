-- #1103: capture the relative's own personnummer at registration.
--
-- The anchor a later BankID binding verifies against. Nullable so relative
-- accounts created before #1103 (e.g. Mutter) are not broken; the registration
-- form requires it for new accounts. Stored as YYYYMMDD-NNNN (13 chars).
ALTER TABLE relatives ADD COLUMN IF NOT EXISTS personnummer VARCHAR(13);
