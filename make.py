#!/usr/bin/env python3
import os

print("🔍 Scanning project files...")

SKIP_DIRS = {".git", "venv", ".venv", "node_modules", "__pycache__", ".github", "k8s"}
all_files = []

for root, dirs, filenames in os.walk("."):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for f in filenames:
        all_files.append(os.path.join(root, f))

basenames = {os.path.basename(p) for p in all_files}
exts = {os.path.splitext(p)[1].lower() for p in all_files}

lang = "Generic Web App"
port = "80"
db_type = None
dockerfile_content = ""
build_steps = ""

if "manage.py" in basenames or ".py" in exts:
    lang = "Python (Django/Flask)"
    port = "8000"
    db_type = "postgres"
    dockerfile_content = """FROM python:3.11-slim AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /install /usr/local
COPY . /app
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
"""
    build_steps = """      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install Dependencies
        run: |
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
"""

elif "pom.xml" in basenames or "build.gradle" in basenames:
    lang = "Java (Spring Boot)"
    port = "8080"
    db_type = "mysql"
    dockerfile_content = """FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /app
COPY pom.xml .
RUN mvn -B dependency:go-offline
COPY src ./src
RUN mvn -B package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=build /app/target/*.jar app.jar
EXPOSE 8080
CMD ["java", "-jar", "app.jar"]
"""
    build_steps = """      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: 'temurin'
          java-version: '17'
      - name: Build with Maven
        run: mvn -B clean package -DskipTests
"""

elif "package.json" in basenames:
    lang = "Node.js"
    port = "3000"
    db_type = "mongodb"
    dockerfile_content = """FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci

FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package*.json ./
RUN npm ci --omit=dev
COPY --from=builder /app/node_modules ./node_modules
COPY . .
EXPOSE 3000
CMD ["npm", "start"]
"""
    build_steps = """      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install dependencies
        run: npm ci
"""

else:
    dockerfile_content = """FROM nginx:alpine
COPY . /usr/share/nginx/html
EXPOSE 80
"""
    build_steps = """      - name: Basic Build Check
        run: echo "Generic project scanned."
"""

print(f"🎯 Detected Project Language: {lang}")

db_service_compose = ""
db_env_lines = []
volume_names = ["grafanadata"]

if db_type == "postgres":
    volume_names.append("pgdata")
    db_service_compose = """  db:
    image: postgres:16-alpine
    restart: always
    environment:
      POSTGRES_DB: mydb
      POSTGRES_USER: myuser
      POSTGRES_PASSWORD: mypassword
    volumes:
      - pgdata:/var/lib/postgresql/data
"""
    db_env_lines.append("      - DATABASE_URL=postgres://myuser:mypassword@db:5432/mydb")

elif db_type == "mysql":
    volume_names.append("mysqldata")
    db_service_compose = """  db:
    image: mysql:8.0
    restart: always
    environment:
      MYSQL_DATABASE: mydb
      MYSQL_ROOT_PASSWORD: rootpassword
    volumes:
      - mysqldata:/var/lib/mysql
"""
    db_env_lines.extend([
        "      - DB_HOST=db",
        "      - DB_NAME=mydb",
    ])

elif db_type == "mongodb":
    volume_names.append("mongodata")
    db_service_compose = """  db:
    image: mongo:7.0
    restart: always
    environment:
      MONGO_INITDB_DATABASE: mydb
    volumes:
      - mongodata:/data/db
"""
    db_env_lines.append("      - MONGO_URI=mongodb://db:27017/mydb")

grafana_host_port = "3001" if port == "3000" else "3000"

web_lines = [
    "services:",
    "  web:",
    "    build: .",
    "    ports:",
    f'      - "{port}:{port}"',
    "    restart: always",
]
if db_env_lines:
    web_lines.append("    environment:")
    web_lines.extend(db_env_lines)
if db_type:
    web_lines.extend([
        "    depends_on:",
        "      - db",
    ])

volumes_lines = ["volumes:"] + [f"  {v}:" for v in volume_names]

compose_parts = ["\n".join(web_lines)]
if db_service_compose:
    compose_parts.append(db_service_compose.rstrip())
compose_parts.append(
    f"""  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "{grafana_host_port}:3000"
    volumes:
      - grafanadata:/var/lib/grafana
    restart: always"""
)
compose_parts.append("\n".join(volumes_lines))

with open("Dockerfile", "w", encoding="utf-8") as f:
    f.write(dockerfile_content)

dockerignore_content = """venv/
.venv/
__pycache__/
.git/
.github/
k8s/
*.pyc
.env
node_modules/
target/
.vscode/
*.log
"""
with open(".dockerignore", "w", encoding="utf-8") as f:
    f.write(dockerignore_content)

with open("docker-compose.yml", "w", encoding="utf-8") as f:
    f.write("\n\n".join(compose_parts) + "\n")

os.makedirs("k8s", exist_ok=True)

k8s_deployment = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-deployment
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web-app
  template:
    metadata:
      labels:
        app: web-app
    spec:
      containers:
        - name: web
          image: my-app-image:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: {port}
"""
with open(os.path.join("k8s", "deployment.yml"), "w", encoding="utf-8") as f:
    f.write(k8s_deployment)

k8s_service = f"""apiVersion: v1
kind: Service
metadata:
  name: app-service
spec:
  type: NodePort
  selector:
    app: web-app
  ports:
    - port: {port}
      targetPort: {port}
      nodePort: 30001
"""
with open(os.path.join("k8s", "service.yml"), "w", encoding="utf-8") as f:
    f.write(k8s_service)

os.makedirs(".github/workflows", exist_ok=True)

cicd_content = f"""name: CI/CD Pipeline ({lang})

on:
  push:
    branches: [ main, master ]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Source Code
        uses: actions/checkout@v4

{build_steps.rstrip()}
      - name: Build and Run Docker Stack
        run: |
          docker compose build --no-cache
          docker compose up -d
          docker ps
"""
with open(os.path.join(".github", "workflows", "deploy.yml"), "w", encoding="utf-8") as f:
    f.write(cicd_content)

print("\n🔥 SUCCESS! Slim DevOps files generated successfully:")
print("  ✔️ Dockerfile (Optimized Multi-Stage Slim)")
print("  ✔️ .dockerignore")
print("  ✔️ docker-compose.yml (Web + DB + Grafana)")
print("  ✔️ k8s/deployment.yml & k8s/service.yml")
print("  ✔️ .github/workflows/deploy.yml")
