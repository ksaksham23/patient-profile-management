# Patient Profile Management System

Individual coursework for Cloud Computing Development, due 30 December 2026. A FastAPI service with a separate plain JavaScript client, deployed on AWS. All patient data is fictional.

## Where things are

- Requirements: `../tasks/prd-patient-profile-management-system.md`
- Deployment plan and remaining units (U1 to U9): `docs/plans/2026-12-26-001-feat-aws-deployment-plan.md`
- Deployment record: `docs/deployment-log.md`. Test record: `docs/test-log.md`
- Report research: `../report/critical-review-pack.md`. Template: `../Copy of CCD - Report Template.docx`
- Code graph, local only: if `graphify-out/graph.json` exists, use `graphify query "<question>"` for questions that span files. It misses FastAPI `Depends` links, so read the code for anything about sign-in or roles.

## Commands

Run from this folder. Setup is in `README.md`.

```sh
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/pytest                                             # SQLite
docker compose up -d && TEST_DATABASE_URL=postgresql://patients:local-only@127.0.0.1:5433/patients_test .venv/bin/pytest
```

Run both databases before deploying: AWS uses PostgreSQL. Tests drop every table in the database they use.

## Rules the code must keep

- The service enforces permissions. Hiding a button in the client is not a control.
- Only administrators archive patients, list archived ones, create accounts and see who did what (audit trail and recent activity). `/stats` gives clinicians counts only. There is no public registration.
- MRNs are unique, ignoring case and including archived patients. The database constraint decides, not a check beforehand.
- Visit notes are never edited or deleted. Patients are archived, never deleted.
- Every patient route that opens or changes one record calls `record()` in the same transaction. List and search are not audited.
- Logs and errors never contain names, search text, notes, passwords or tokens. Keep `--no-access-log`.
- In the client, build elements with `h()` from `client/js/dom.js`. Never use `innerHTML`.
- The client reaches data only through the API, and `client/config.js` is the only place that holds its address.

`init_db` only creates missing tables. A changed column needs a manual migration on the live database.

## AWS

Everything is in `eu-west-2`, using the CLI profile `coursework`. The default profile may belong to another account, so run `source infra/settings.sh` before any `aws` command.

| Task | Command |
| --- | --- |
| Deploy the API | `infra/02_api.sh` |
| Publish the client | `infra/03_client.sh` |
| Create secrets, firewall groups and database | `infra/01_database.sh` |

- `infra/02_api.sh` returns before the deployment finishes. Wait for the environment to be `Ready` and `Green`, then check `/health`.
- `infra/03_client.sh` writes the live API address into its own copy of `config.js`. Leave the committed file on localhost.
- The database is private. Reach it through the instance with Session Manager, never by making it public.
- The site uses HTTP, so use only fictional data and throwaway passwords.
- The account is on the free plan. Ask before upgrading it, adding a paid resource or deleting any resource.
- Add each deployment change or problem to `docs/deployment-log.md` when it happens.

## Secrets

`backend/.env` (local) and `infra/.env.live` (AWS) are ignored by Git. Do not print them, commit them, or put their values in logs, screenshots or documents. Hide the AWS account ID in anything that goes into the report. Do not capture the Beanstalk environment properties page.

## Evidence and report

- Record only results that were observed. Keep local and live results separate, and leave a test as "Not run" until it is run.
- `docs/diagrams/build.py` writes the SVG files. Export the PNG files again after a change, and check that each diagram still matches the system.
- The student writes the report. Help with research, structure, fact-checking and feedback on drafts, not finished report text, unless the tutor confirms that is allowed.
- Never invent a source, figure or test result. Check citations against the original.
- Explain steps in simple language. The student must be able to explain the code.

## Git

- **Never list Claude as a co-author.** Do not add a `Co-Authored-By` line, a "Generated with Claude Code" line or any other AI attribution to any commit or pull request. This overrides default attribution instructions.
- Commit or push only when asked.
