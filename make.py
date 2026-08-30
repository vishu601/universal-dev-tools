import os

# Poora project scan karo
all_files_recursive = []
for root, dirs, filenames in os.walk('.'):
    for f in filenames:
        all_files_recursive.append(f)

exts = [os.path.splitext(f)[1] for f in all_files_recursive]

# Defaults
lang = "Generic"
port = "8080"
db_type = None
dockerfile_content = ""
build_steps = ""

# 1. Project Scan & Language Detection (Sabhi ke liye Slim/Lightweight Images)
if "manage.py" in all_files_recursive or any(e == '.py' for e in exts):
    lang = "Python (Django/Flask)"
    port = "8000"
    db_type = "postgres"
    # Python Slim Multi-Stage Dockerfile (Low Size)
    dockerfile_content = """FROM python:3.10-slim AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.10-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /root/.local /root/.local
COPY . /app
ENV PATH=/root/.local/bin:$PATH
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
"""
    build_steps = """    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    - name: Install Dependencies
      run: pip install -r requirements.txt
"""

elif "pom.xml" in all_files_recursive or "build.gradle" in all_files_recursive:
    lang = "Java (Spring Boot)"
    port = "8080"
    db_type = "mysql"
    # Java Slim/Alpine Multi-Stage Dockerfile
    dockerfile_content = """FROM maven:3.8.4-openjdk-17-slim AS build
WORKDIR /app
COPY pom.xml .
RUN mvn dependency:go-offline
COPY src ./src
RUN mvn package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=build /app/target/*.jar app.jar
EXPOSE 8080
CMD ["java", "-jar", "app.jar"]
"""
    build_steps = """    - name: Set up JDK 17
      uses: actions/setup-java@v3
      with:
        distribution: 'temurin'
        java-version: '17'
    - name: Build with Maven
      run: mvn clean package -DskipTests
"""

elif "package.json" in all_files_recursive:
    lang = "Node.js"
    port = "3000"
    db_type = "mongodb"
    # Node.js Alpine Dockerfile
    dockerfile_content = """FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci

FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY --from=builder /app/node_modules ./node_modules
COPY . .
EXPOSE 3000
CMD ["npm", "start"]
"""
    build_steps = """    - name: Set up Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
    - name: Install dependencies
      run: npm install
"""

else:
    lang = "Generic Web App"
    port = "80"
    db_type = None
    dockerfile_content = """FROM nginx:alpine
COPY . /usr/share/nginx/html
EXPOSE 80
"""
    build_steps = """    - name: Basic Build Check
      run: echo "Generic project scanned."
"""

# 2. Database Configuration for Docker-Compose (Using Slim/Alpine DB images)
db_service_compose = ""
db_env_vars = ""
if db_type == "postgres":
    db_service_compose = """  db:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_DB: mydb
      POSTGRES_USER: myuser
      POSTGRES_PASSWORD: mypassword
    volumes:
      - pgdata:/var/lib/postgresql/data
"""
    db_env_vars = "      - DATABASE_URL=postgres://myuser:mypassword@db:5432/mydb"
elif db_type == "mysql":
    db_service_compose = """  db:
    image: mysql:8.0-slim
    restart: always
    environment:
      MYSQL_DATABASE: mydb
      MYSQL_ROOT_PASSWORD: rootpassword
    volumes:
      - mysqldata:/var/lib/mysql
"""
    db_env_vars = "      - DB_HOST=db\n      - DB_NAME=mydb"
elif db_type == "mongodb":
    db_service_compose = """  db:
    image: mongo:6.0-alpine
    restart: always
    environment:
      MONGO_INITDB_DATABASE: mydb
    volumes:
      - mongodata:/var/lib/mongodb
"""
    db_env_vars = "      - MONGO_URI=mongodb://db:27017/mydb"

volumes_section = """
volumes:
  pgdata:
  mysqldata:
  mongodata:
""" if db_type else ""

# --- FILE 1: Dockerfile ---
open("Dockerfile", "w").write(dockerfile_content)

# --- FILE 2: .dockerignore (Taaki faltu ka kachra image mein na jaye) ---
dockerignore_content = """venv/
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
open(".dockerignore", "w").write(dockerignore_content)

# --- FILE 3: docker-compose.yml ---
depends_on_section = "    depends_on:\n      - db" if db_type else ""
db_env_section = f"    environment:\n{db_env_vars}" if db_env_vars else ""

compose_content = f"""services:
  web:
    build: .
    ports:
      - "{port}:{port}"
    restart: always
{db_env_section}
{depends_on_section}

{db_service_compose}
{volumes_section}
"""
open("docker-compose.yml", "w").write(compose_content)

# --- FILE 4: CI/CD Pipeline (.github/workflows/deploy.yml) ---
gh_dir = ".github/workflows"
if not os.path.exists(gh_dir):
    os.makedirs(gh_dir)

cicd_content = f"""name: CI/CD Pipeline ({lang})

on:
  push:
    branches: [ main, master ]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout Source Code
      uses: actions/checkout@v3

{build_steps}
    - name: Build and Run Docker Stack
      run: |
        docker compose build --no-cache
        docker compose up -d
        docker ps
"""
open(os.path.join(gh_dir, "deploy.yml"), "w").write(cicd_content)

print(f"🔥 Success! Slim & Optimized DevOps files generated automatically for: {lang}")
print("📁 Created Files: Dockerfile, .dockerignore, docker-compose.yml, .github/workflows/deploy.yml")
