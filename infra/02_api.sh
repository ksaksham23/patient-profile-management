#!/bin/bash
# Deploy the API to Elastic Beanstalk. Creates the environment on the first run
# and updates it with a new version afterwards.
set -euo pipefail
cd "$(dirname "$0")"
source ./settings.sh
source ./.env.live

ensure_role() { # name, then policy ARNs
  local role=$1
  shift
  if ! aws iam get-role --role-name "$role" >/dev/null 2>&1; then
    aws iam create-role --role-name "$role" --assume-role-policy-document "$TRUST" \
      --query Role.RoleName --output text
  fi
  for policy in "$@"; do
    aws iam attach-role-policy --role-name "$role" --policy-arn "arn:aws:iam::aws:policy/$policy"
  done
}
trust() {
  printf '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"%s"},"Action":"sts:AssumeRole"}]}' "$1"
}
INSTANCE_ROLE=patient-profile-ec2
SERVICE_ROLE=patient-profile-beanstalk
TRUST=$(trust ec2.amazonaws.com) ensure_role $INSTANCE_ROLE \
  AWSElasticBeanstalkWebTier AmazonSSMManagedInstanceCore
TRUST=$(trust elasticbeanstalk.amazonaws.com) ensure_role $SERVICE_ROLE \
  service-role/AWSElasticBeanstalkEnhancedHealth AWSElasticBeanstalkManagedUpdatesCustomerRolePolicy
if ! aws iam get-instance-profile --instance-profile-name $INSTANCE_ROLE >/dev/null 2>&1; then
  aws iam create-instance-profile --instance-profile-name $INSTANCE_ROLE >/dev/null
  aws iam add-role-to-instance-profile --instance-profile-name $INSTANCE_ROLE --role-name $INSTANCE_ROLE
  aws iam wait instance-profile-exists --instance-profile-name $INSTANCE_ROLE
  sleep 10 # new roles take a few seconds to reach EC2
fi

version=v$(date +%Y%m%d-%H%M%S)
bundle=$(./build_bundle.sh)
store=$(aws elasticbeanstalk create-storage-location --query S3Bucket --output text)
aws s3 cp "$bundle" "s3://$store/$APP_NAME/$version.zip" --only-show-errors
aws elasticbeanstalk create-application-version --application-name "$APP_NAME" --version-label "$version" \
  --source-bundle "S3Bucket=$store,S3Key=$APP_NAME/$version.zip" --auto-create-application >/dev/null

status=$(aws elasticbeanstalk describe-environments --environment-names "$ENV_NAME" --no-include-deleted \
  --query 'Environments[0].Status' --output text)
if [ "$status" != None ]; then
  aws elasticbeanstalk update-environment --environment-name "$ENV_NAME" --version-label "$version" \
    --query '[EnvironmentName,VersionLabel,Status]' --output text
  exit
fi

DB_HOST=$(aws rds describe-db-instances --db-instance-identifier "$DB_ID" \
  --query 'DBInstances[0].Endpoint.Address' --output text)
VPC=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC" Name=default-for-az,Values=true \
  --query 'Subnets[].SubnetId' --output text | tr '\t' ',')
API_GROUP=$(aws ec2 describe-security-groups --filters Name=group-name,Values=patient-profile-api \
  "Name=vpc-id,Values=$VPC" --query 'SecurityGroups[0].GroupId' --output text)
STACK=$(aws elasticbeanstalk list-available-solution-stacks \
  --query 'SolutionStacks[?contains(@,`Amazon Linux 2023`) && ends_with(@,`Python 3.12`)] | [0]' --output text)

# The options file holds secrets, so only this user can read it and it is always removed.
umask 077
options=$(mktemp)
trap 'rm -f "$options"' EXIT
export DB_HOST VPC SUBNETS API_GROUP INSTANCE_ROLE SERVICE_ROLE CLIENT_URL
export DB_PASSWORD JWT_SECRET SEED_ADMIN_EMAIL SEED_ADMIN_PASSWORD SEED_CLINICIAN_PASSWORD
python3 - "$options" <<'PY'
import json, os, sys

e = os.environ
settings = {
    "aws:elasticbeanstalk:environment": {
        "EnvironmentType": "SingleInstance",
        "ServiceRole": e["SERVICE_ROLE"],
    },
    "aws:ec2:vpc": {
        "VPCId": e["VPC"],
        "Subnets": e["SUBNETS"],
        "AssociatePublicIpAddress": "true",
    },
    "aws:ec2:instances": {"InstanceTypes": "t3.micro"},
    "aws:autoscaling:launchconfiguration": {
        "IamInstanceProfile": e["INSTANCE_ROLE"],
        "SecurityGroups": e["API_GROUP"],
        "DisableIMDSv1": "true",
    },
    "aws:elasticbeanstalk:healthreporting:system": {"SystemType": "enhanced"},
    "aws:elasticbeanstalk:application:environment": {
        "DATABASE_URL": f"postgresql://patients:{e['DB_PASSWORD']}@{e['DB_HOST']}:5432/patients?sslmode=require",
        "JWT_SECRET": e["JWT_SECRET"],
        "ALLOWED_ORIGINS": e["CLIENT_URL"],
        **{k: e[k] for k in ("SEED_ADMIN_EMAIL", "SEED_ADMIN_PASSWORD", "SEED_CLINICIAN_PASSWORD")},
    },
}
json.dump(
    [
        {"Namespace": space, "OptionName": name, "Value": value}
        for space, options in settings.items()
        for name, value in options.items()
    ],
    open(sys.argv[1], "w"),
)
PY
aws elasticbeanstalk create-environment --application-name "$APP_NAME" --environment-name "$ENV_NAME" \
  --cname-prefix "$CNAME_PREFIX" --version-label "$version" --solution-stack-name "$STACK" \
  --option-settings "file://$options" --query '[EnvironmentName,VersionLabel,Status]' --output text
