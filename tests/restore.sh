#!/bin/sh
# Disposable repository and synthetic data only.
set -eu
umask 077
work=$(mktemp -d)
export DATA_DIR="$work/db" RESTIC_REPOSITORY="$work/repository" RESTIC_PASSWORD_FILE="$work/key"
export CHORTOQ_MODE=demo
python -c 'import secrets; print(secrets.token_urlsafe())' > "$RESTIC_PASSWORD_FILE"
restic init
python -B - <<'PY'
import server, sqlite3, operations, os
from pathlib import Path
server.setup()
with sqlite3.connect(server.DB) as db:
    db.execute("INSERT INTO requests(token,number) VALUES('demo','CH-TEST')")
operations.cfg.LIVE=True  # exercise the backup branch on the disposable DB
operations.maintain(Path(os.environ['DATA_DIR'])/'backups')
PY
restic restore latest --tag chortoq --target "$work/restored"
python - "$work/restored" <<'PY'
import sqlite3,sys
from pathlib import Path
file,=Path(sys.argv[1]).rglob('*.sqlite3')
with sqlite3.connect(file) as db:
    assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    assert db.execute('select number from requests').fetchall()==[('CH-TEST',)]
print('Encrypted restore and SQLite integrity OK')
PY
