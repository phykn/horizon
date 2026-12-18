UPDATE invoices SET due_at = date(issued_at, '+30 days') WHERE due_at IS NULL;
