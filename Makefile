# ==============================================================================
# Makefile Otomasi MLOps & Deployment Kubernetes - Proyek OryzAI
# Urutan standar: build -> push / minikube-load -> deploy -> verify
# ==============================================================================

DOCKER_USER ?= tapolta
TAG ?= latest

SERVICES := frontend segmentation classification aggregation

.PHONY: help build push minikube-load deploy verify undeploy compose-up compose-down monitoring-up monitoring-down mlflow-log

help:
	@echo "Target otomasi OryzAI yang tersedia:"
	@echo "  make build           - Build keempat Docker image (multi-stage, non-root)"
	@echo "  make push            - Tag & push keempat image ke Docker Hub ($(DOCKER_USER)/oryzai-*)"
	@echo "  make minikube-load   - Muat keempat image lokal ke dalam cluster Minikube"
	@echo "  make deploy          - Apply seluruh manifest Kubernetes di folder k8s/"
	@echo "  make verify          - Verifikasi status Pod, Service, ConfigMap, Secret, PVC, & HPA"
	@echo "  make compose-up      - Jalankan 4 service + MLflow + Prometheus + Grafana secara lokal"
	@echo "  make compose-down    - Matikan seluruh container Docker Compose"
	@echo "  make mlflow-log      - Catat eksperimen & daftarkan model v1 ke MLflow Server (:5000)"

# 1. Build keempat image dari root repository
build:
	docker build -f docker/frontend/Dockerfile -t oryzai-frontend:$(TAG) .
	docker build -f docker/segmentation-service/Dockerfile -t oryzai-segmentation:$(TAG) .
	docker build -f docker/classification-service/Dockerfile -t oryzai-classification:$(TAG) .
	docker build -f docker/aggregation-service/Dockerfile -t oryzai-aggregation:$(TAG) .

# 2a. Tag & Push ke Docker Hub (sesuai Lampiran A laporan)
push: build
	@for svc in $(SERVICES); do \
		docker tag oryzai-$$svc:$(TAG) $(DOCKER_USER)/oryzai-$$svc:$(TAG); \
		docker push $(DOCKER_USER)/oryzai-$$svc:$(TAG); \
	done

# 2b. Load image langsung ke Minikube (untuk demo lokal cepat tanpa pull ulang)
minikube-load: build
	@for svc in $(SERVICES); do \
		minikube image load oryzai-$$svc:$(TAG); \
	done

# 3. Deploy seluruh objek Kubernetes secara berurutan
deploy:
	kubectl apply -f k8s/configmap.yaml
	kubectl apply -f k8s/secret.yaml
	kubectl apply -f k8s/pvc.yaml
	kubectl apply -f k8s/segmentation.yaml
	kubectl apply -f k8s/classification.yaml
	kubectl apply -f k8s/aggregation.yaml
	kubectl apply -f k8s/frontend.yaml
	kubectl apply -f k8s/hpa.yaml

# 4. Verifikasi rollout & status seluruh objek cluster
verify:
	kubectl rollout status deployment/segmentation-service --timeout=90s
	kubectl rollout status deployment/classification-service --timeout=90s
	kubectl rollout status deployment/aggregation-service --timeout=90s
	kubectl rollout status deployment/frontend --timeout=90s
	kubectl get pods,svc,deploy,cm,secret,pvc,hpa

undeploy:
	kubectl delete -f k8s/ --ignore-not-found=true

# Jalankan 4 service OryzAI + stack MLOps (MLflow, Prometheus, Grafana) sekaligus
compose-up:
	docker compose -f docker/docker-compose.yml -f mlops/docker-compose.monitoring.yml up --build -d

compose-down:
	docker compose -f docker/docker-compose.yml -f mlops/docker-compose.monitoring.yml down

# Jalankan stack monitoring & MLflow saja
monitoring-up:
	docker compose -f mlops/docker-compose.monitoring.yml up -d

monitoring-down:
	docker compose -f mlops/docker-compose.monitoring.yml down

# Catat parameter, metrik uji, artefak, & registrasi model ke MLflow
mlflow-log:
	MLFLOW_TRACKING_URI=http://127.0.0.1:5000 python3 mlops/mlflow_tracking.py