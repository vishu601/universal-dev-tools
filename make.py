import os

files = os.listdir('.')
exts = [os.path.splitext(f)[1] for f in files]

lang, port, docker = "Generic", "8080", "FROM ubuntu:latest\nWORKDIR /app\nCOPY . /app"

if "artisan" in files or ".php" in exts:
    lang, port, docker = "PHP", "80", 'FROM php:8.2-apache\nWORKDIR /var/www/html\nCOPY . /var/www/html\nEXPOSE 80'
elif "manage.py" in files or ".py" in exts:
    lang, port, docker = "Python", "8000", 'FROM python:3.10\nWORKDIR /app\nCOPY . /app\nRUN pip install -r requirements.txt\nCMD ["python", "app.py"]'
elif "package.json" in files or ".js" in exts or ".ts" in exts:
    lang, port, docker = "Node.js", "3000", 'FROM node:18\nWORKDIR /app\nCOPY package*.json ./\nRUN npm install\nCOPY . .\nEXPOSE 3000\nCMD ["npm", "start"]'
elif "pom.xml" in files or "build.gradle" in files or ".java" in exts:
    lang, port, docker = "Java", "8080", 'FROM openjdk:17-jdk-slim\nWORKDIR /app\nCOPY . .\nCMD ["java", "-jar", "app.jar"]'
elif "go.mod" in files or ".go" in exts:
    lang, port, docker = "Go", "8080", 'FROM golang:1.20\nWORKDIR /app\nCOPY . .\nRUN go build -o main .\nCMD ["./main"]'
elif "Cargo.toml" in files or ".rs" in exts:
    lang, port, docker = "Rust", "8080", 'FROM rust:latest\nWORKDIR /app\nCOPY . .\nRUN cargo build --release\nCMD ["./target/release/app"]'
elif ".rb" in files or "Gemfile" in files:
    lang, port, docker = "Ruby", "3000", 'FROM ruby:3.1\nWORKDIR /app\nCOPY . /app\nRUN bundle install\nCMD ["rails", "server", "-b", "0.0.0.0"]'
elif ".cpp" in files or ".cc" in files or ".h" in exts:
    lang, port, docker = "C++", "8080", 'FROM gcc:latest\nWORKDIR /app\nCOPY . .\nRUN g++ -o main main.cpp\nCMD ["./main"]'

open("Dockerfile", "w").write(docker)

compose = f"version: '3.8'\nservices:\n  web:\n    build: .\n    ports:\n      - \"{port}:{port}\""
open("docker-compose.yml", "w").write(compose)

os.makedirs(".github/workflows", exist_ok=True)
cicd = f"name: CI/CD\non: [push]\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v3\n      - name: Build {lang} App\n        run: docker build -t my-app ."
open(".github/workflows/ci.yml", "w").write(cicd)

print(f"🔥 {lang} project detected! Dockerfile, docker-compose.yml & CI/CD generated successfully!")
