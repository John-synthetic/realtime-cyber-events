terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_pubsub_topic" "cyber_events" {
  name = "cyber-events"
}

resource "google_pubsub_topic" "dead_letter" {
  name = "cyber-events-dlq"
}

resource "google_pubsub_subscription" "dataflow" {
  name  = "cyber-events-dataflow"
  topic = google_pubsub_topic.cyber_events.id

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.dead_letter.id
    max_delivery_attempts = 10
  }
}

resource "google_bigtable_instance" "online_features" {
  name         = "online-features"
  instance_type = "PRODUCTION"
  cluster {
    cluster_id   = "online-features-c1"
    zone         = "${var.region}-a"
    num_nodes    = 3
    storage_type = "SSD"
  }
}
