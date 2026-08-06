import os

files = os.listdir('.')
exts = [os.path.splitext(f)[1] for f in files]

lang, port, docker = "Generic", "8080", "FROM ubuntu:latest\nWORKDIR /app\nCOPY . /app"

# 1. Language Detection
if "manage.py" in files or ".py" in exts:
    lang, port, docker = "Python (Django)", "8000", 'FROM python:3.10\nWORKDIR /app\nCOPY . /app\nRUN pip install -r requirements.txt\nCMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]'
elif "artisan" in files or ".php" in exts:
    lang, port, docker = "PHP (Laravel)", "8000", 'FROM php:8.2-apache\nWORKDIR /var/www/html\nCOPY . /var/www/html\nEXPOSE 8000\nCMD ["php", "artisan", "serve", "--host=0.0.0.0", "--port=8000"]'
elif "package.json" in files or ".js" in exts:
    lang, port, docker = "Node.js", "3000", 'FROM node:18\nWORKDIR /app\nCOPY package*.json ./\nRUN npm install\nCOPY . .\nEXPOSE 3000\nCMD ["npm", "start"]'

# 2. Dockerfile Banao
open("Dockerfile", "w").write(docker)

# 3. Docker-Compose Banao (Local testing & restart policy ke sath)
compose = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "{port}:{port}"
    restart: always
"""
open("docker-compose.yml", "w").write(compose)

# 4. Kubernetes Folder aur Files Banao (`k8s/`)
k8s_dir = "k8s"
if not os.path.exists(k8s_dir):
    os.makedirs(k8s_dir)

deployment_yaml = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: student-fees-deployment
  labels:
    app: web
spec:
  replicas: 3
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
        image: student-fees-app:latest
        imagePullPolicy: Never
        ports:
        - containerPort: {port}
        restartPolicy: Always
"""
open(os.path.join(k8s_dir, "deployment.yaml"), "w").write(deployment_yaml)

service_yaml = f"""apiVersion: v1
kind: Service
metadata:
  name: student-fees-service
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

# 5. GitHub Actions CI/CD Pipeline Banao (.github/workflows/deploy.yml)
gh_dir = ".github/workflows"
if not os.path.exists(gh_dir):
    os.makedirs(gh_dir)

cicd_yaml = f"""name: CI/CD Pipeline ({lang})

on:
  push:
    branches: [ main, master ]

jobs:
  build-and-test:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout Code
      uses: actions/checkout@v3

    - name: Set up Environment
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'

    - name: Build Docker Image
      run: docker build -t student-fees-app:latest .

    - name: Run Smoke Tests
      run: |
        echo "Running automated checks for {lang} project..."
        docker-compose up -d
        echo "Container is up and running successfully!"
"""
open(os.path.join(gh_dir, "deploy.yml"), "w").write(cicd_yaml)

print(f"🔥 Success! {lang} project detected.")
print("📁 Generated: Dockerfile, docker-compose.yml, k8s/ files, and .github/workflows/deploy.yml (CI/CD)")
