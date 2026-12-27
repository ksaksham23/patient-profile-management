# Deployment Log

Region `eu-west-2` (London). Times are Nepal time. Deployment scripts are in `infra/`. This log contains no secrets.

## Account checks, 26 December 2026

| Check | Result |
| --- | --- |
| Account plan | Free plan, active, USD 120 credit remaining, ends 26 June 2027 |
| Budget | "My Zero-Spend Budget" exists, set before any resource was created |
| Root account | MFA on, no access keys |
| Daily identity | `coursework-admin`, separate from root. MFA was not yet enabled when checked. |

## Steps

| No. | Step | Script | Result |
| --- | --- | --- | --- |
| 1 | Built the API bundle from a fixed file list and started it locally | `infra/build_bundle.sh` | `/health` returned `ok`. No `.env` or database file in the bundle. |
| 2 | Generated new live secrets in an ignored file | `infra/01_database.sh` | Local passwords are not reused |
| 3 | Created security groups `patient-profile-api` and `patient-profile-db` | `infra/01_database.sh` | Port 5432 accepts traffic only from the API group |
| 4 | Created RDS `patient-profile-db`: PostgreSQL 16.16, `db.t4g.micro`, 20 GB gp3, single-AZ | `infra/01_database.sh` | Encrypted, not public, 1 day of automated backups |
| 5 | Published the client to S3 bucket `patient-profile-client-bcdf4c` | `infra/03_client.sh` | Page and scripts return 200 |
| 6 | Created IAM roles `patient-profile-ec2` and `patient-profile-beanstalk` | `infra/02_api.sh` | AWS managed policies only |
| 7 | Created Beanstalk environment `patient-profile-live`: single `t3.micro`, Python 3.12 on Amazon Linux 2023 v4.16.0 | `infra/02_api.sh` | Ready and Green, `/health` returned `ok` |
| 8 | The post-deploy hook created the tables and seeded data | `backend/.platform/hooks/postdeploy/01_database.sh` | Administrator and clinician sign-in worked, and five patients were listed |
| 9 | Deployed a second version, `v20261226-214243` | `infra/02_api.sh` | Still five patients, so the seed step is repeatable |
| 10 | Removed the three seed settings from the environment | AWS CLI `update-environment` | Only `DATABASE_URL`, `JWT_SECRET`, `ALLOWED_ORIGINS` and `PYTHONPATH` remain |
| 11 | Restarted the app server | AWS CLI `restart-app-server` | A patient created beforehand was still present |

## Live addresses

- Client: http://patient-profile-client-bcdf4c.s3-website.eu-west-2.amazonaws.com
- API: http://patient-profile-api-bcdf4c.eu-west-2.elasticbeanstalk.com

## Firewall check

Port 80 on the API is public. Port 5432 accepts only the API security group. Port 8000 did not answer from the internet.

## Problems and fixes

| No. | Problem | Cause | Fix |
| --- | --- | --- | --- |
| P1 | AWS refused every S3, RDS, EC2 and IAM call | `coursework-admin` had been created without a permissions policy | Attached `AdministratorAccess` from the root account, then repeated the checks |
| P2 | Patient search took 2153 ms (p95) from Nepal, above the 1-second target | Network delay. The server handled each search in 28 ms or less, and the local connection averaged 443 ms per ping. | None. Recorded as a limitation; retest on a faster connection. |
