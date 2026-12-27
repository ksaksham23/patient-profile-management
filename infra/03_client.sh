#!/bin/bash
# Publish the web client to an S3 static website. Safe to rerun.
set -euo pipefail
cd "$(dirname "$0")"
source ./settings.sh

if ! aws s3api head-bucket --bucket "$CLIENT_BUCKET" >/dev/null 2>&1; then
  aws s3api create-bucket --bucket "$CLIENT_BUCKET" \
    --create-bucket-configuration "LocationConstraint=$AWS_DEFAULT_REGION" >/dev/null
fi
# Public read is needed for website hosting. The bucket holds only client files.
aws s3api put-public-access-block --bucket "$CLIENT_BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=false,RestrictPublicBuckets=false
aws s3api put-bucket-policy --bucket "$CLIENT_BUCKET" --policy \
  "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Principal\":\"*\",\"Action\":\"s3:GetObject\",\"Resource\":\"arn:aws:s3:::$CLIENT_BUCKET/*\"}]}"
aws s3 website "s3://$CLIENT_BUCKET" --index-document index.html

build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
cp -R ../client/. "$build"
echo "export const API_BASE_URL = \"$API_URL\";" > "$build/config.js"
aws s3 sync "$build" "s3://$CLIENT_BUCKET" --delete --exclude '*.DS_Store' \
  --cache-control no-cache --only-show-errors
echo "$CLIENT_URL"
