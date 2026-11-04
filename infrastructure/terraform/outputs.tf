output "data_lake_buckets" { value = module.data_lake.bucket_names }
output "database_secret_arn" {
  value     = module.database.master_user_secret_arn
  sensitive = true
}
output "api_deployment_note" { value = module.serving.deployment_note }
