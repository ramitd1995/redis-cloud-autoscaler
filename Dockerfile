ARG cloud
FROM --platform=linux/amd64 ${cloud:+"831059512818.dkr.ecr.ap-south-1.amazonaws.com/utility/docker/library/"}python:3.11.9-slim

ENV PYTHONDONTWRITEBYTECODE=1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED=1

# Args passed in the build command
ARG SSH_PRIVATE_KEY
ARG SSH_PUBLIC_KEY
ARG SERVICE_NAME

RUN apt-get update && \
    apt-get install -y \
    git \
    gcc \
    openssh-server \
    curl

# Authorize SSH Host
RUN mkdir -p /root/.ssh && \
    chmod 0700 /root/.ssh && \
    ssh-keyscan bitbucket.org >> /root/.ssh/known_hosts && \
    ssh-keyscan github.com >> /root/.ssh/known_hosts

# Add the keys and set permissions
RUN echo "$SSH_PRIVATE_KEY" > /root/.ssh/id_ed25519 && \
    echo "$SSH_PUBLIC_KEY" > /root/.ssh/id_ed25519.pub && \
    chmod 600 /root/.ssh/id_ed25519 && \
    chmod 600 /root/.ssh/id_ed25519.pub

WORKDIR /redis-cloud
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /redis-cloud

# Run as non-root user
USER 1000

# Run the script
ENTRYPOINT ["python3","-m","redis_autoscaler.main"]