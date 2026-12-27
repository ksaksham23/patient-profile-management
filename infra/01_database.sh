#!/bin/bash
# Create live secrets, security groups and a private PostgreSQL database.
# Safe to rerun: anything that already exists is kept.
set -euo pipefail
cd "$(dirname "$0")"
source ./settings.sh

if [ ! -f .env.live ]; then
  umask 077
  {
    echo "DB_PASSWORD=$(openssl rand -hex 20)"
    echo "JWT_SECRET=$(openssl rand -hex 32)"
    echo "SEED_ADMIN_EMAIL=admin@example.com"
    echo "SEED_ADMIN_PASSWORD=$(openssl rand -hex 8)"
    echo "SEED_CLINICIAN_PASSWORD=$(openssl rand -hex 8)"
  } > .env.live
fi
source ./.env.live

vpc=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)

group_id() {
  aws ec2 describe-security-groups --filters "Name=group-name,Values=$1" "Name=vpc-id,Values=$vpc" \
    --query 'SecurityGroups[0].GroupId' --output text
}
ensure_group() {
  local id
  id=$(group_id "$1")
  if [ "$id" = None ]; then
    id=$(aws ec2 create-security-group --group-name "$1" --description "$2" --vpc-id "$vpc" \
      --query GroupId --output text)
  fi
  echo "$id"
}
api_group=$(ensure_group patient-profile-api "Patient Profile API instance")
db_group=$(ensure_group patient-profile-db "Patient Profile database")

rules=$(aws ec2 describe-security-groups --group-ids "$db_group" \
  --query 'length(SecurityGroups[0].IpPermissions)' --output text)
if [ "$rules" = 0 ]; then
  aws ec2 authorize-security-group-ingress --group-id "$db_group" --protocol tcp --port 5432 \
    --source-group "$api_group" --query Return --output text
fi

if ! aws rds describe-db-instances --db-instance-identifier "$DB_ID" >/dev/null 2>&1; then
  version=$(aws rds describe-db-engine-versions --engine postgres --engine-version 16 \
    --query 'DBEngineVersions[-1].EngineVersion' --output text)
  aws rds create-db-instance --db-instance-identifier "$DB_ID" \
    --engine postgres --engine-version "$version" --db-instance-class db.t4g.micro \
    --allocated-storage 20 --storage-type gp3 --storage-encrypted \
    --db-name patients --master-username patients --master-user-password "$DB_PASSWORD" \
    --vpc-security-group-ids "$db_group" --no-publicly-accessible --no-multi-az \
    --backup-retention-period "${BACKUP_DAYS:-1}" --no-auto-minor-version-upgrade \
    --query 'DBInstance.[DBInstanceIdentifier,EngineVersion,DBInstanceStatus]' --output text
fi
