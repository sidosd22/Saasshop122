# Frigo Manager

Offline cold-storage management software: chambers, customer lots, bons d'entrée/sortie with freinte (shrinkage) and storage billing, invoicing, payments, accounting, HACCP temperature logs, staff and payroll, backups. Multilingual (FR / AR / EN) with country presets (currency, tax, numbering).

Version 1.1.2. Requires Python 3.11+ (3.12 recommended for the Windows release).

## Run from source

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # fully pinned; edit requirements.in and regenerate to change versions
python -m frigo_gestion_pro.app.main   # run from the directory that contains frigo_gestion_pro/
```

Application data lives outside the code: `%LOCALAPPDATA%\FrigoGestionPro` on Windows, `~/.local/share/FrigoGestionPro` elsewhere (override with `FRIGO_DATA_DIR`).

## Test

```bash
python -m pytest -q        # from the directory that contains frigo_gestion_pro/
```

## Build the Windows release

See `packaging/README_BUILD_WINDOWS.md`. The build runs the test suite first and produces `dist/FrigoManager/FrigoManager.exe`.

## Security model

- Passwords: Argon2id, minimum 8 characters, lockout after 5 failed attempts for 15 minutes.
- Role-based permissions (OWNER, MANAGER, EMPLOYEE) enforced in the service layer; the authenticated session is the only source of identity.
- Licences: Ed25519-signed, bound to the machine ID, with explicit feature lists.
- Backups: SQLite online backup with SHA-256 checksum and integrity check; restore accepts only Frigo Manager databases.

Client-side licence enforcement can be bypassed by someone with the source code; use code signing and binary distribution for commercial protection.

## Licence

Proprietary. All rights reserved.
