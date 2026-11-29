PROJECT_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
COMPOSE := docker compose -f $(PROJECT_DIR)/docker-compose.yml
K8S_DIR := $(PROJECT_DIR)/k8s
NAMESPACE ?= ticketing
APP_VERSION ?= 0.1.0

.PHONY: help up down destroy build rebuild ps logs backend-test k8s-apply k8s-status k8s-delete

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "%-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

up: ## Build and start the app with Docker Compose
	$(COMPOSE) up -d --build

down: ## Stop the app and retain the database volume
	$(COMPOSE) down

destroy: ## Stop the app and delete its database volume
	$(COMPOSE) down -v

build: ## Build the backend and frontend images
	$(COMPOSE) build

rebuild: ## Rebuild images without using the build cache
	$(COMPOSE) build --no-cache

ps: ## Show Compose service status
	$(COMPOSE) ps

logs: ## Follow Compose logs (use SERVICE=backend|frontend|db to filter)
	$(COMPOSE) logs -f $(SERVICE)

backend-test: ## Run backend tests using the local Python environment
	cd $(PROJECT_DIR)/backend && python -m pytest -q

k8s-apply: ## Apply all Kubernetes manifests (secrets must already exist)
	kubectl apply -f $(K8S_DIR)/namespace.yml
	kubectl apply -n $(NAMESPACE) -f $(K8S_DIR)

k8s-status: ## Show Kubernetes resources in the project namespace
	kubectl get all -n $(NAMESPACE)

k8s-delete: ## Delete Kubernetes resources in the project namespace
	kubectl delete -n $(NAMESPACE) -f $(K8S_DIR) --ignore-not-found
