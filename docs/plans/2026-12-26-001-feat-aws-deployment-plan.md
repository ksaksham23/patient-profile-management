---
title: "feat: Deploy to AWS, collect evidence and submit"
type: feat
date: 2026-12-26
origin: ../tasks/prd-patient-profile-management-system.md
---

# feat: Deploy to AWS, collect evidence and submit

## Summary

Put the finished application on AWS, test it live, capture 13 pieces of evidence, and complete the report for submission on 30 December 2026. The API runs on Elastic Beanstalk, the data on RDS for PostgreSQL, and the web client on S3. All of it is in `eu-west-2`.

**Target repo:** `patient-profile-system`. Paths are relative to it. The PRD and report template sit one folder above.

## Problem Frame

The application passes its tests locally, but nothing is live. The demonstration, deployment and management marks all need a running cloud service. Four days remain, and the report carries most of the marks, so deployment must be small and repeatable.

---

## Current State

Checked on 26 December with read-only AWS calls.

| Item | Result |
| --- | --- |
| CLI profile `coursework` | Connected as `coursework-admin`, region `eu-west-2` |
| Permissions | **Blocked.** S3, RDS, EC2, IAM and Budgets calls are refused. No policy grants them. |
| Budget alert, root MFA, account plan | Unknown until permissions are fixed |
| Supported Python platform, instance sizes, PostgreSQL version | Unknown until permissions are fixed |
| Git | Repository exists, nothing committed |
| Report template | Found: `../Copy of CCD - Report Template.docx` |

---

## Requirements

**Account and cost**

- R1. A budget alert exists before any billable resource is created. (US-002)
- R2. Root has MFA, and daily work uses `coursework-admin`. (US-002)

**Deployment**

- R3. Live `/health` returns 200 with database `ok`. (US-004)
- R4. RDS is private, and port 5432 accepts traffic only from the API's security group. (US-004)
- R5. The live client works against the live API, and CORS allows only the client's origin. (US-015)
- R6. Data survives an app server restart. (US-015)
- R7. No secret appears in Git, the upload bundle, logs, screenshots or the report. (NFR-1)
- R8. Each step, setting and error is recorded in `docs/deployment-log.md` when it happens. (US-004)

**Evidence and report**

- R9. Live tests L1 to L11 have recorded results. (US-016)
- R10. Captures E1 to E13 are saved with captions. (US-017)
- R11. The report follows the template headings, in 3,000 to 4,000 words with at least 20 matched Harvard references. (US-018 to US-022)
- R12. AWS resources are removed once the marking arrangements allow it. (US-023)

---

## Key Technical Decisions

- KTD1. **Create resources with AWS CLI scripts in `infra/`.** They can be rerun, and they give the report an accurate ordered record. A Terraform build stays out of scope.
- KTD2. **Choose the bucket name and Beanstalk address prefix first.** Both URLs are then known in advance, so CORS and the client setting are right on the first deployment.
- KTD3. **Create the API's security group before RDS and Beanstalk.** RDS can then allow that group alone, with no circular dependency.
- KTD4. **Create RDS outside Beanstalk.** Rebuilding the environment cannot delete the data. (see origin)
- KTD5. **Start FastAPI with a `Procfile` on port 8000.** FastAPI needs an ASGI server, and Beanstalk's proxy already forwards to 8000.
- KTD6. **Build the upload from an explicit file list.** `backend/` holds `.env` and `patients.db`, so zipping the folder would leak secrets.
- KTD7. **Create tables and seed data in a post-deploy hook.** RDS is private, so the laptop cannot reach it. The hook seeds only while the seed settings exist, and the seed script is already safe to rerun.
- KTD8. **Use new secrets for the live system.** Local passwords and the local JWT secret are not reused.
- KTD9. **Connect to RDS with `sslmode=require`.** RDS for PostgreSQL 15 and later requires TLS by default. This encrypts traffic but does not verify the server certificate, which the report should state.
- KTD10. **Use Session Manager for server access.** It opens no SSH port. It also supplies the table listing for E4 and the "login to the underlying VM" item in template section 3.3.
- KTD11. **Require IMDSv2 on the instance.** This is safer, and it makes Beanstalk use a launch template, which new AWS accounts require.
- KTD12. **Keep HTTP on both sides.** A stated limitation, acceptable only with fictional data and throwaway passwords. (see origin)

---

## High-Level Technical Design

```mermaid
flowchart TB
  U[Browser] -->|HTTP: page files| S3[S3 static website]
  U -->|HTTP port 80: JSON and JWT| EB
  subgraph VPC[Default VPC, eu-west-2]
    EB[Elastic Beanstalk, one instance<br/>proxy to FastAPI on 8000]
    RDS[(RDS PostgreSQL<br/>not public)]
    EB -->|TLS port 5432, API security group only| RDS
  end
  DEV[AWS CLI, profile coursework] -->|version bundle| EB
  DEV -->|client files| S3
```

Order of work:

```mermaid
flowchart TB
  U1[U1 Fix account access] --> U2[U2 Deployment files]
  U2 --> U3[U3 Network and database]
  U3 --> U4[U4 API live]
  U4 --> U5[U5 Client live]
  U5 --> U6[U6 Live tests]
  U6 --> U7[U7 Evidence]
  U7 --> U8[U8 Report and submission]
  U8 --> U9[U9 Shutdown]
```

The critical review in U8 does not depend on AWS. It starts now, in parallel with U1.

---

## Schedule

| Date | Build | Student |
| --- | --- | --- |
| Sat 26 Dec | U1, U2, start U3 | Fix permissions, email the tutor, start the critical review |
| Sun 27 Dec | U3, U4, U5. **Feature freeze** | Finish the critical review, read the code |
| Mon 28 Dec | U6, U7 | Take captures, draft template section 3 |
| Tue 29 Dec | Fixes to the log or diagram only | Introduction, conclusion, references, proofreading |
| Wed 30 Dec | None | Submit in the morning, save the receipt |

**Checkpoint:** if `/health` is not live by 14:00 on Sunday 27 December, stop optional work and fix only the deployment.

---

## Implementation Units

### U1. Fix account access

- **Goal:** `coursework-admin` can create the resources, with cost controls in place.
- **Requirements:** R1, R2
- **Dependencies:** None
- **Files:** `docs/deployment-log.md` (create)
- **Approach:** The student signs in as root and attaches `AdministratorAccess` to `coursework-admin`. The student confirms MFA on root and `coursework-admin`, and creates the zero-spend budget if it is missing. The read-only checks are then repeated to fill the unknowns in Current State.
- **Test expectation:** none -- account configuration.
- **Verification:** Read calls to S3, RDS, EC2, IAM and Budgets succeed. The budget is listed. The log records the account plan, Python platform, instance sizes and PostgreSQL version.

### U2. Prepare deployment files

- **Goal:** A safe, repeatable API bundle, and a clean first commit.
- **Requirements:** R7, R8
- **Dependencies:** None. Can proceed while U1 is being fixed.
- **Files:** `backend/Procfile`, `backend/.platform/hooks/postdeploy/01_database.sh`, `infra/build_bundle.sh`, `infra/settings.example.sh`, `tests/test_bundle.py` (create); `.gitignore`, `README.md` (modify)
- **Approach:** The bundle contains the `app` package, `requirements.txt`, the `Procfile` and the hook. The hook must keep its execute permission. Extend `.gitignore` to cover `.env.*` except `.env.example`, because the current rule matches only `.env`. Live settings go in the ignored file `infra/.env.live`. Commit only after the student agrees.
- **Test scenarios:**
  - The built bundle has `Procfile` and `requirements.txt` at its root.
  - With `.env` and `patients.db` present in `backend/`, neither is in the bundle.
  - The hook inside the bundle is executable.
  - The existing 44 API tests still pass on SQLite and PostgreSQL.
- **Verification:** The unpacked bundle starts locally with the `Procfile` command. The staged file list contains no secret file.

### U3. Create the network rules and database

- **Goal:** A private PostgreSQL database that only the API can reach.
- **Requirements:** R1, R4, R8
- **Dependencies:** U1
- **Files:** `infra/01_database.sh` (create), `docs/deployment-log.md` (modify)
- **Approach:** Create the API security group, then a database group that allows 5432 from it. Create one small single-AZ PostgreSQL 16 instance with encrypted storage, no public access, and automated backups at the longest retention the plan allows. Generate the password from URL-safe characters, because it goes inside `DATABASE_URL`.
- **Test expectation:** none -- infrastructure, verified by inspection.
- **Verification:** The instance is available and not public. The only inbound rule on its group is 5432 from the API group. A connection from the laptop fails.

### U4. Put the API online

- **Goal:** The full API runs on Beanstalk with seeded data.
- **Requirements:** R3, R6, R7, R8
- **Dependencies:** U2, U3
- **Files:** `infra/02_api.sh` (create), `docs/deployment-log.md` (modify)
- **Approach:** Create the instance role with `AWSElasticBeanstalkWebTier` and `AmazonSSMManagedInstanceCore`, and the service role with the two Beanstalk managed policies. Create a single-instance environment on a supported Python platform. Settings go in environment properties. After seeding is confirmed, remove the three seed settings.
- **Test scenarios:**
  - `GET /health` returns 200 with database `ok`.
  - Administrator and clinician sign-in both succeed, and five patients are listed.
  - Deploying again leaves five patients and three accounts.
  - A request without a token returns 401.
  - Port 8000 is unreachable from the internet.
- **Verification:** All scenarios pass, and environment health is acceptable. The log records URL, environment name, region, instance type and platform version.

### U5. Put the client online

- **Goal:** The web client works from its public address.
- **Requirements:** R5, R7
- **Dependencies:** U4
- **Files:** `infra/03_client.sh` (create), `docs/deployment-log.md` (modify)
- **Approach:** Create a bucket that holds only client files, with website hosting and public read. Generate `config.js` with the live API address at upload time, so the committed file still points to localhost. The bucket name must not include a personal name or the account ID.
- **Test scenarios:**
  - The live page loads, and a clinician signs in and sees the patient list.
  - The API allows the client's origin and returns no allow-origin header for another origin.
  - The bucket contains only client files.
- **Verification:** Sign-in, search, create, edit and note flows work with no browser console errors.

### U6. Run the live tests

- **Goal:** Measured live results that the report can cite.
- **Requirements:** R6, R9
- **Dependencies:** U5
- **Files:** `infra/measure_latency.py`, `docs/test-results/live-latency.txt` (create); `docs/test-log.md` (modify)
- **Approach:** Run L1 to L11 as written in the test log. Send at least 20 requests each to `/health` and patient search, and note that they were measured from Nepal to London. Record failures as they happen.
- **Test scenarios:** L1 to L11 in `docs/test-log.md`. L8 restarts the app server and checks that a new patient remains. L9 finds one `X-Request-ID` in the service log.
- **Verification:** Every live row has a date, an actual result and a status. A missed latency target is reported, not hidden.

### U7. Capture the evidence

- **Goal:** Thirteen captures that support the demonstration and management marks.
- **Requirements:** R7, R10
- **Dependencies:** U6
- **Files:** `docs/screenshots/` (create), `docs/diagrams/build.py`, `docs/diagrams/README.md` (modify)
- **Approach:** Follow the E1 to E13 list in PRD section 6. The student takes the captures while signed in as `coursework-admin`. Crop or mask the account ID, the environment properties, and any token in the network view. Also capture a version update, the scaling options and a Session Manager login, which template section 3.3 names. Correct the architecture diagram to match what was built, and remove its "Planned" label.
- **Test expectation:** none -- evidence collection.
- **Verification:** Files E1 to E13 exist, each with a caption. A second look at each image finds no secret or account ID.

### U8. Write and submit the report

- **Goal:** A submitted report with a saved receipt.
- **Requirements:** R11
- **Dependencies:** None for template section 2. U7 for the rest of the report.
- **Files:** The student's copy of `../Copy of CCD - Report Template.docx`
- **Approach:** The student writes the report in the third person. The template adds points the PRD does not mention, listed below.
- **Test expectation:** none -- written work.
- **Verification:** PRD checks US-018 to US-022 pass, the uploaded file opens, and the receipt is saved.

| Template section | Add to the PRD's list |
| --- | --- |
| 1 | State the provider, service model, technology and service clearly |
| 2.2 | Cover FaaS as well as IaaS, PaaS and SaaS |
| 2.4 | Compare SLAs as well as services and prices |
| 2.5 | Name the language, IDE and frameworks |
| 3.1.2, 3.1.3 | Explain algorithms and the most important code |
| 3.3 | Start, stop, delete, update version, scale up and out, log in to the VM |

### U9. Shut down

- **Goal:** No further use of credits or charges.
- **Requirements:** R12
- **Dependencies:** U8, and the tutor's answer on keeping the URL live
- **Files:** `infra/99_teardown.sh` (create)
- **Approach:** List every resource and get the student's confirmation before deleting anything. Remove the environment, database, client bucket, security groups and roles. Then delete the access key.
- **Test expectation:** none -- operational.
- **Verification:** Each service lists no project resources, and billing shows no new usage a few days later.

---

## Scope Boundaries

- No new application features.
- No load balancer, multi-AZ database, auto scaling or Terraform. The report discusses them as future work.
- No real patient data.

### Deferred to Follow-Up Work

- CloudFront HTTPS for the client and API, only if U1 to U7 finish early.

---

## Risks & Dependencies

| Risk | Response |
| --- | --- |
| The free plan may not allow Beanstalk or RDS. AWS documents only "select services". | U1 checks the plan, and U3 tests RDS first. If blocked, stop and ask. Upgrading could charge the payment card, so it needs the cardholder's agreement. |
| The free plan ends after six months or when credits run out, and the account then closes. | Check credits daily until submission. Save all evidence locally. |
| Permissions are not fixed in time | U2 and the critical review continue meanwhile. |
| A pinned package fails to install on the Beanstalk Python version | Match the platform to Python 3.12 if offered. Otherwise rerun the tests on the platform's version first. |
| Seed settings or `DATABASE_URL` appear in a console capture | Remove seed settings after use, and never capture the properties page. |
| The student cannot explain the code | Read `main.py`, `security.py` and `routers/patients.py` on 27 December. |

---

## Open Questions

- What is the exact cutoff time on 30 December, and in which timezone?
- What AI help is allowed, and must it be declared? The code, diagrams, tests and these scripts were AI-assisted.
- Must the live URL stay up during marking?
- Which word range applies? The template says 2,000 to 4,000 and the handbook 3,000 to 4,000. This plan targets 3,500, which fits both.

---

## Sources & Research

- [Beanstalk Procfile](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/python-configuration-procfile.html): start command and port 8000 (KTD5)
- [Beanstalk launch templates](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/environments-cfg-autoscaling-launch-templates.html): requirement for new accounts (KTD11)
- [Beanstalk instance profiles](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/concepts-roles-instance.html): role policies (U4)
- [RDS for PostgreSQL TLS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html): TLS default (KTD9)
- [AWS free plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html): credits, expiry and account closure
