resource "aws_ecs_cluster" "this" { name = "${var.name}-cluster" }
resource "aws_cloudwatch_log_group" "api" {
  name              = "/ecs/${var.name}/api"
  retention_in_days = 30
}
data "aws_region" "current" {}
resource "aws_ecs_task_definition" "api" {
  family                   = "${var.name}-api"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  container_definitions    = jsonencode([{ name = "api", image = var.api_image, essential = true, portMappings = [{ containerPort = 8000, protocol = "tcp" }], environment = [{ name = "GENOMEFLOW_S3_GOLD_BUCKET", value = var.data_lake_bucket }], logConfiguration = { logDriver = "awslogs", options = { awslogs-group = aws_cloudwatch_log_group.api.name, awslogs-region = data.aws_region.current.name, awslogs-stream-prefix = "api" } } }])
}
