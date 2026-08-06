import os

files = os.listdir('.')
exts = [os.path.splitext(f)[1] for f in files]

lang, port, docker, db_type = "Generic", "8080", "FROM ubuntu:latest\nWORKDIR /app\nCOPY . /app", None

# 1. Language aur Database Detection
if "manage.py" in files or ".py" in exts:
    lang, port, docker = "Python (Django)", "8000", 'FROM python:3.10\nWORKDIR /app\nCOPY . /app\nRUN pip install -r requirements.txt\nCMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]'
    db_type = "postgres"
elif "artisan" in files or ".php" in exts:
    lang, port, docker = 'FROM php:8.2-apache\nWORKDIR /var/www/html\nCOPY . /var/www/html\nEXPOSE 8000\nCMD ["php", "artisan", "serve", "--host=0.0.0.0", "--port=8000"]', "8000"
    db_type = "mysql"
elif "package.json" in files or ".js" in exts:
    lang, port, docker = 'FROM node:18\nWORKDIR /app\nCOPY package*.json ./\nRUN npm install\nCOPY . .\nEXPOSE 3000\nCMD ["npm", "start"]', "3000"
    db_type = "mongo"

# 2. Dockerfile banao
open("Dockerfile", "w").write(docker)

# 3. Docker-Compose banao (Local testing ke liye)
compose = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "{port}:{port}"
"""
open("docker-compose.yml", "w").write(compose)

# 4. Kubernetes Folder aur Manifests banao (K8s)
k8s_dir = "k8s"
if not os.path.exists(k8s_dir):
    os.makedirs(k8s_dir)

# Deployment YAML (Jo containers ko zinda rakhega aur scale karega)
deployment_yaml = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: vishu-app-deployment
  labels:
    app: web
spec:
  replicas: 3  # Hamesha 3 containers chalte rahenge!
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: vishu-app:latest
        imagePullPolicy: Never # Local minikube/kind ke liye
        ports:
        - containerPort: {port}
"""
open(os.path.join(k8s_dir, "deployment.yaml"), "w").write(deployment_yaml)

# Service YAML (Jo bahar se traffic andar bhejega)
service_yaml = f"""apiVersion: v1
kind: Service
metadata:
  name: vishu-app-service
spec:
  selector:
    app: web
  ports:
    - protocol: TCP
      port: 80
      targetPort: {port}
  type: NodePort
"""
open(os.path.join(k8s_dir, "service.yaml"), "w").write(service_yaml)

print(f"🔥 {lang} project detected! Dockerfile, Docker-Compose, aur `k8s/` folder ke andar Kubernetes files successfully generate ho gayi hain!")
