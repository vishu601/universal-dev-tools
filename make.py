import os

files = os.listdir('.')
exts = [os.path.splitext(f)[1] for f in files]

lang, port, docker, db_type = "Generic", "8080", "FROM ubuntu:latest\nWORKDIR /app\nCOPY . /app", None

# 1. Language aur Database Detection
if "artisan" in files or ".php" in exts:
    lang, port, docker = "PHP (Laravel)", "8000", 'FROM php:8.2-apache\nWORKDIR /var/www/html\nCOPY . /var/www/html\nRUN docker-php-ext-install pdo pdo_mysql\nEXPOSE 8000\nCMD ["php", "artisan", "serve", "--host=0.0.0.0", "--port=8000"]'
    db_type = "mysql"
elif "manage.py" in files or ".py" in exts:
    lang, port, docker = "Python (Django)", "8000", 'FROM python:3.10\nWORKDIR /app\nCOPY . /app\nRUN pip install -r requirements.txt\nCMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]'
    db_type = "postgres"
elif "package.json" in files or ".js" in exts or ".ts" in exts:
    lang, port, docker = "Node.js", "3000", 'FROM node:18\nWORKDIR /app\nCOPY package*.json ./\nRUN npm install\nCOPY . .\nEXPOSE 3000\nCMD ["npm", "start"]'
    db_type = "mongo"

# 2. Dockerfile banao
open("Dockerfile", "w").write(docker)

# 3. Docker-Compose (Web + Auto Database Service) banao
if db_type == "mysql":
    compose = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "{port}:{port}"
    depends_on:
      - db
    environment:
      - DB_HOST=db
      - DB_DATABASE=mydb
      - DB_USERNAME=root
      - DB_PASSWORD=secret

  db:
    image: mysql:8.0
    restart: always
    environment:
      MYSQL_DATABASE: mydb
      MYSQL_ROOT_PASSWORD: secret
    ports:
      - "3306:3306"
    volumes:
      - db_data:/var/lib/mysql

volumes:
  db_data:
"""
elif db_type == "postgres":
    compose = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "{port}:{port}"
    depends_on:
      - db
    environment:
      - DB_HOST=db
      - DB_NAME=mydb
      - DB_USER=postgres
      - DB_PASSWORD=secret

  db:
    image: postgres:15
    restart: always
    environment:
      POSTGRES_DB: mydb
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: secret
    ports:
      - "5432:5432"
    volumes:
      - db_data:/var/lib/postgresql/data

volumes:
  db_data:
"""
else:
    compose = f"""version: '3.8'
services:
  web:
    build: .
    ports:
      - "{port}:{port}"
"""

open("docker-compose.yml", "w").write(compose)

# 4. CI/CD file banao
os.makedirs(".github/workflows", exist_ok=True)
cicd = f"""name: CI/CD
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build {lang} App & Database Config
        run: docker compose build
"""
open(".github/workflows/ci.yml", "w").write(cicd)

print(f"🔥 {lang} project detected! Web + Database docker-compose.yml generated successfully!")
