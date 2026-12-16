# Changelog

## v0.5.8-004 - 2026-11-15

- Added a sales history entry in Caja with folio, date, session, and date filters.
- Added historical sale details backed by persisted sale and sale-detail values.
- Added lookup for PDFs in `data/tickets/YYYY/MM/` and legacy `reports/ticket_ID.pdf` files.
- Added open PDF, open ticket folder, and missing-ticket regeneration actions.
- Ensured ticket lookup and regeneration do not create sales or change inventory.
- Added isolated regression tests for history, PDF compatibility, and data integrity.