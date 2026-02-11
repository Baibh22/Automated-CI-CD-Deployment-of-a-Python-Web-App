# FastAPI CI/CD on AWS EC2

## Overview
Production-grade CI/CD pipeline that builds, tests, containerizes, and deploys a FastAPI service to AWS EC2 using GitHub Actions and Docker Hub.

## Architecture
```
Developer Push
     |
GitHub Actions
  |   |   |
  |   |   +--> Docker Build + Push (Docker Hub)
  |   +--> Pytest
  +--> SSH Deploy to EC2
                 |
             Docker Engine
                 |
           fastapi-cicd
```

## Folder Structure
```
.
├── app
│   ├── api
│   │   └── routes.py
│   ├── core
│   │   ├── config.py
│   │   └── logging.py
│   └── main.py
├── tests
│   ├── test_health.py
│   └── test_root.py
├── .github
│   └── workflows
│       └── ci-cd.yml
├── .dockerignore
├── Dockerfile
└── requirements.txt
```

## Application
Endpoints:
- GET /
- GET /health

Environment-based configuration:
- APP_APP_NAME
- APP_ENVIRONMENT
- APP_LOG_LEVEL
- APP_HOST
- APP_PORT

Logging is configured to stdout with structured timestamps and levels.

## Local Run
```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Docker Run
```
docker build -t fastapi-cicd:local .
docker run -p 8000:8000 -e APP_ENVIRONMENT=local -e APP_LOG_LEVEL=INFO fastapi-cicd:local
```

## CI/CD Workflow
The GitHub Actions workflow:
- Runs pytest
- Builds and pushes a Docker image tagged with the commit SHA and latest
- Deploys to EC2 via SSH

Secrets required:
- DOCKERHUB_USERNAME
- DOCKERHUB_TOKEN
- EC2_HOST
- EC2_USER
- EC2_SSH_KEY

## Deployment Logic
Deployment uses a pre-flight container to verify health on an alternate port before switching:
1. Pull image by commit SHA
2. Run pre-flight container on port 8001
3. Health check /health
4. Replace active container on port 8000
5. Record active color for rollback visibility

Rollback strategy:
- If pre-flight health checks fail, the new container is removed and the previous container stays active
- If the live container fails after switch, the pipeline restarts the previous image from the last active container

## AWS EC2 Setup
1. Launch EC2 (Ubuntu 22.04 LTS)
2. Open inbound security group ports:
   - 22 (SSH)
   - 8000 (App) or 80 (Nginx)
3. SSH into the instance
4. Install Docker
```
sudo apt-get update -y
sudo apt-get install -y docker.io curl
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER
```
5. Reconnect SSH session so group changes apply

## Optional Nginx Reverse Proxy
If you want port 80 public exposure:
```
sudo apt-get install -y nginx
```
Example Nginx config:
```
server {
    listen 80;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

## Basic Monitoring
- Enable CloudWatch metrics and logs with the Amazon CloudWatch Agent
```
sudo apt-get install -y amazon-cloudwatch-agent
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-config-wizard
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a start
```
- Container health: Docker healthcheck runs every 30s and the pipeline verifies /health

## Deployment Commands (Manual)
```
docker pull <dockerhub-username>/fastapi-cicd:<commit-sha>
docker rm -f fastapi-cicd || true
docker run -d --name fastapi-cicd -p 8000:8000 --restart unless-stopped -e APP_ENVIRONMENT=production -e APP_LOG_LEVEL=INFO <dockerhub-username>/fastapi-cicd:<commit-sha>
```

## Metrics to Mention in Interviews
- Reduced deployment time from manual release to automated pipeline with one-click deployments
- Improved reliability with automated health checks and rollback on failure
- Standardized delivery with consistent Docker builds across environments
