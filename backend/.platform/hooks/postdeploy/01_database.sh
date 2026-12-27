#!/bin/bash
# Runs on the instance after each deployment. RDS is private, so tables cannot
# be created from a laptop. Demonstration data is added only while the seed
# settings exist; remove them from the environment once seeding is confirmed.
set -euo pipefail
cd /var/app/current
python=$(ls /var/app/venv/*/bin/python | head -n 1)

if [ -n "${SEED_ADMIN_PASSWORD:-}" ]; then
  "$python" -m app.seed
else
  "$python" -m app.init_db
fi
