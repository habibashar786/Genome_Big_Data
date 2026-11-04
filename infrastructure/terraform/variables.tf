variable "aws_region" {
  type    = string
  default = "eu-central-1"
}
variable "environment" {
  type    = string
  default = "dev"
}
variable "project_name" {
  type    = string
  default = "genomeflow"
}
variable "vpc_cidr" {
  type    = string
  default = "10.42.0.0/16"
}
variable "api_image" {
  type    = string
  default = "public.ecr.aws/docker/library/python:3.12-slim"
}
variable "frontend_image" {
  type    = string
  default = "public.ecr.aws/nginx:1.27-alpine"
}
variable "db_username" {
  type    = string
  default = "genomeflow"
}
variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}
variable "enable_managed_data_services" {
  type    = bool
  default = false
  validation {
    condition     = var.enable_managed_data_services == false
    error_message = "Managed data services require a cost and networking review."
  }
}
