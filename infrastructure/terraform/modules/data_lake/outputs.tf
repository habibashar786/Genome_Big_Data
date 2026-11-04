output "bucket_names" { value = { for zone, bucket in aws_s3_bucket.zone : zone => bucket.bucket } }
