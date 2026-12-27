"""The deployment bundle must start the API and must never carry local secrets."""

import os
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_bundle_has_what_beanstalk_needs_and_no_secrets(tmp_path):
    backend = tmp_path / "backend"
    shutil.copytree(
        ROOT / "backend", backend, ignore=shutil.ignore_patterns(".env", "*.db", "__pycache__")
    )
    (backend / ".env").write_text("JWT_SECRET=local-secret")
    (backend / "patients.db").write_text("local data")
    (backend / "app" / ".env").write_text("JWT_SECRET=local-secret")

    output = tmp_path / "api.zip"
    subprocess.run(
        [ROOT / "infra" / "build_bundle.sh", output],
        env={**os.environ, "BACKEND_DIR": str(backend)},
        check=True,
    )

    with zipfile.ZipFile(output) as bundle:
        names = bundle.namelist()
        hook = bundle.getinfo(".platform/hooks/postdeploy/01_database.sh")
    assert {"Procfile", "requirements.txt", "app/main.py"} <= set(names)
    assert not [name for name in names if ".env" in name or name.endswith(".db")]
    assert hook.external_attr >> 16 & 0o100, "the hook must stay executable"
