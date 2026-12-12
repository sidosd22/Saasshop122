# Frigo Manager — Release Notes

## v1.1.2 — Adversarial QA hardening

Security and correctness pass performed before marketing release.

Security
- Permission checks now trust only the session operator authenticated in this process. Caller-supplied `user=` objects, instance attributes and `operator_user` arguments can no longer elevate a call (forged-operator regression test added).
- Changing one's own password always requires the current password, including for OWNER accounts.
- Only a superuser can reset another superuser's password.
- Settings writes (`save_setting`, `save_settings_bulk`, `set_country`) require `settings.edit`. Interface language stays available to every role.
- Password minimum raised from 6 to 8 characters (setup wizard, user creation, password reset, validators).
- Backup restore rejects SQLite files that are not Frigo Manager databases, and removes stale `-wal`/`-shm` sidecars before swapping in a restored database.
- Windows hardware-ID probes (WMIC / PowerShell) run from absolute System32 paths, so a PATH-planted binary cannot spoof the licence machine ID.
- Log redaction inspects the rendered message (including arguments) and no longer redacts ordinary words such as "login".

Correctness
- Document numbers (invoices, bons, receipts, expenses, transactions, lots) are allocated from the highest stored numeric suffix. Database errors are propagated instead of silently replaced by timestamp or random numbers.
- Cancelling an invoice releases its exit shipment, so the shipment can be invoiced again.
- Temperature readings cannot be post-dated or backdated, must be finite (and humidity 0-100), and are attributed to the authenticated operator.
- Activation before login: a new customer with no valid licence reaches the activation screen (machine ID and key) before the login. Before this fix, activation lived inside the main window, which opens only after the licence check, so a fresh install could not be activated.
- The licence success message shows the edition and company. It printed the raw `{info.edition}` and `{info.company_name}` placeholders in every language.
- The activation screen, its close button and the "licence required" messages are translated (Arabic and English were showing French).
- Employees with payroll history cannot be deleted (deactivate instead); chambers with temperature (HACCP) history cannot be deleted; customers with payments or shipments cannot be deleted.
- Message boxes are localized: 26 previously French-only dialog texts now have Arabic and English copy.
- Payroll: outstanding employee advances are recovered from the next salary payment. Only the net cash amount is booked as a salary expense, so advance plus net salary equals the amount due.
- Interface: visible French copy in the sidebar, home, settings tabs, dialogs and table headers is now translated for Arabic and English (dialog classes previously without a translator now have one).
- Brand: new vector logo and mark, with a dark-background wordmark for dark surfaces.
- Application source is valid on Python 3.11 (the declared minimum); two f-strings that used nested double quotes were rewritten.
- Arabic and mixed-language text: pasted bidi isolate characters (U+2066 to U+2069 and U+202A to U+202E) are removed before shaping and before any text is drawn. This fixes the "LRI not allowed here" error on Windows builds without libraqm, and stops empty boxes from appearing in Latin text in PDFs.
- Invoice line descriptions are stored without invisible bidi controls.
- Invoice and delivery-note headers omit empty phone, e-mail, RC and NIF fields instead of printing dangling labels.
- Home screen version badge shows the real application version (1.1.2) in French, Arabic and English; the stale "v3.0 Enterprise" labels are removed.
- Delivery notes (bon d'entrée and bon de sortie) print in French, Arabic or English, following the application language. Titles, table headers, signature lines and the "N/A" placeholders are translated, and empty customer, date, lot or product fields print a dash instead of "None".
- Arabic PDFs keep Latin tokens (dates, vehicle plates, references and amounts such as 2026-12-10, 00000-16-000 and 5,000.00 DZD) in their correct order, both with libraqm and on builds without it.
- Arabic lines that start with a Latin word (for example a company address written in French) keep their right-to-left order on builds without libraqm.
- The amount sentence under an invoice total and the payment receipt amount use the document language.
- Invoices follow the application language, like delivery notes: labels, statuses (Émise, Impayée, Payée…), column headers, the default tax name (TVA / VAT / الرسم على القيمة المضافة), the company legal identifiers (Arabic names for RC, NIF, NIS and AI) and number formats are all in that language. A company tax name entered by the user is printed as entered, and so are customer and product names (an Arabic product name stays Arabic inside a French line).
- Storage and service lines written when an invoice is created follow the application language at that moment, for example "تخزين دجاج مجمد - 98.00 كغ صافي (1 يوم @ 5.00 د.ج)" or "Stockage Poulet - 98,00 kg net (1 jour @ 5,00 DA)".
- Arabic invoices print amounts, quantities and totals inside their columns; previously they could disappear outside the table.
- Arabic text in PDFs (invoices, receipts and delivery notes) is drawn 50% larger, so it reads at the same size as the French and English text beside it. A token wider than its cell (a long number or e-mail address) is broken onto a second line instead of being cut at the edge of the image.
- Arabic names and phrases inside French or English documents sit in a left-to-right line, so labels keep their order (for example "Client: شركة …" and "Adresse: …").
- Phone numbers inside Arabic text, such as +213 (0) 550 00 00 00, stay in one piece and keep their order.
- Payment receipts: the date is labelled "Payment date" (it was labelled "Invoice date"), payment modes are translated (Espèces / نقداً / Cash), and the default note follows the language.
- The exit delivery note shows the same currency mark as its amounts (DA / د.ج / DZD) in its amount column header, instead of the ISO code.
- Signature lines sit under their labels in Arabic documents (right-aligned, like the labels). The invoice header lists two legal identifiers per line, so a label never separates from its value.
- Empty fields print the placeholder of their document: "Non renseigné" in French, "غير متوفر" in Arabic and "N/A" in English. A receipt without a reference, and a delivery note without a driver or vehicle plate, no longer prints an English "N/A" in a French or Arabic document.
- Dates in invoices, delivery notes and payment receipts follow the date format chosen in Settings (DD/MM/YYYY by default). Before, they printed ISO dates such as 2026-12-10 whatever the setting.
- French documents use sentence case in their labels, for example "Mode de paiement", "Montant payé", "Total hors taxes (HT)" and "Accusé de réception client". The delivery-note labels follow the same rule.
- In Arabic invoices, the quantity and total cells are vertically centred next to the Arabic description, so each row lines up.
- Vendor only, never shipped: `licence_admin/licence_dashboard.py` issues one signed licence per customer machine. Before signing, it checks that the private key matches the public key in the application, keeps a history of issued licences, exports them to CSV, and verifies any licence the same way the application does. The private key stays outside the project.
- Licence binding: the machine ID now uses only the Windows hardware identifiers (motherboard UUID, CPU ID, BIOS serial). Renaming the PC, changing the network card or upgrading Windows no longer breaks a licence. Licences issued with the previous ID format must be reissued.

Tests
- 113 automated tests (25 previous + 29 in `tests/test_attack_hardening.py` + 9 in `tests/test_delivery_notes.py` + 17 in `tests/test_invoice_language.py` + 4 in `tests/test_pdf_direction.py` + 2 in `tests/test_invoice_header.py` + 4 in `tests/test_pdf_wording.py` + 5 in `tests/test_activation_before_login.py` + 4 in `tests/test_arabic_text_size.py` + 11 in `tests/test_licence_admin.py` + 3 in `tests/test_machine_id_stability.py`), all passing.
- Offscreen Qt smoke tests: main window builds in French, Arabic and English; first-run owner setup completes end to end.

Known limits
- The licence check is enforced in the desktop client. As with any offline desktop product, a determined user with the source can bypass it; protect distribution with code signing and binary packaging.
- Windows GUI and EXE launch still require verification on Windows with PySide6.
- Invoices, delivery notes and receipts follow the application language; there is no separate document-language setting yet. Storage and service lines written at invoice creation keep the language they were created in.
- Arabic text in PDFs is embedded as an image: it prints sharply, but it cannot be selected or searched in a PDF viewer.
- Reports other than invoices, receipts and delivery notes (the inventory report and the salary slip, for example) are still printed in French only.

## v1.1.1 — Branding Release

This release introduces the new professional **Frigo Manager** visual identity across the desktop shell.

Included:
- Professional Frigo Manager wordmark and application mark.
- Windows/application icon assets (`.ico`, PNG variants).
- Application icon set at Qt runtime.
- Login screen branding.
- Main window/sidebar branding.
- Home dashboard hero branding.
- PyInstaller EXE icon configuration.
- Bundled assets included by the existing PyInstaller specification.

QA hardening completed during review:
- Fixed one-time fixed-batch fee duplication on partial exits.
- Preserved pallet counts on exit shipment line items and recorded the final exit date.
- Prevented unrecoverable batches when all weight is removed but tracked containers remain.
- Prevented duplicate invoices from one exit shipment and added a SQLite migration for the source link.
- Corrected single-ended financial report date filters, as-of receivables, and custom slash-prefix invoice numbering.
- Corrected the tax metric label to “tax invoiced” and localized the accounting dashboard in French, Arabic, and English.
- Removed `shell=True` from fixed Windows hardware-ID commands.
- Raised the allowed `cryptography` dependency to the patched 50.x line after the dependency audit flagged the previously allowed 46.x release.
- Updated the Windows build script to install its build-only PyInstaller dependency before packaging.

Validation performed in the review environment:
- Python bytecode compilation: PASS
- Automated tests: PASS (25 tests: 18 original + 7 added QA regression tests)
- Branding asset/spec checks: PASS

Note: PySide6/Windows GUI execution is not available in this Linux build environment, so the final Windows GUI/EXE launch still requires verification on a Windows machine with the project's supported Python/PySide6 environment.
