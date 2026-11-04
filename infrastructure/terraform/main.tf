locals {
  name = "${var.project_name}-${var.environment}"
  tags = { Project = "GenomeFlow", Environment = var.environment, ManagedBy = "Terraform", DataClass = "public-or-synthetic-only" }
}
module "network" {
  source   = "./modules/network"
  name     = local.name
  vpc_cidr = var.vpc_cidr
}
module "data_lake" {
  source = "./modules/data_lake"
  name   = local.name
}
module "database" {
  source             = "./modules/database"
  name               = local.name
  private_subnet_ids = module.network.private_subnet_ids
  vpc_id             = module.network.vpc_id
  db_username        = var.db_username
  instance_class     = var.db_instance_class
}
module "serving" {
  source           = "./modules/serving"
  name             = local.name
  api_image        = var.api_image
  frontend_image   = var.frontend_image
  data_lake_bucket = module.data_lake.bucket_names.gold
}
