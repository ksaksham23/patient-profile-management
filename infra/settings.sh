# Shared, non-secret deployment settings. Secrets live in infra/.env.live.
export AWS_PROFILE=coursework
export AWS_DEFAULT_REGION=eu-west-2
export AWS_PAGER=""
APP_NAME=patient-profile
ENV_NAME=patient-profile-live
CNAME_PREFIX=patient-profile-api-bcdf4c
CLIENT_BUCKET=patient-profile-client-bcdf4c
DB_ID=patient-profile-db
API_URL=http://$CNAME_PREFIX.$AWS_DEFAULT_REGION.elasticbeanstalk.com
CLIENT_URL=http://$CLIENT_BUCKET.s3-website.$AWS_DEFAULT_REGION.amazonaws.com
