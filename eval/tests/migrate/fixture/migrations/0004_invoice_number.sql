ALTER TABLE invoices ADD COLUMN invoice_number TEXT;
CREATE INDEX idx_invoices_number ON invoices(invoice_number);
