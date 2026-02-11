# Use the official Python image from the Docker Hub as the base image.
FROM us-central1-docker.pkg.dev/k8s-staging-images/agent-sandbox/python-runtime-sandbox:latest-main

USER root

# Install git
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/* && \
    git config --global user.name "Deep Agent Coder" && \
    git config --global user.email "deepagentcoder@calibo.com"

# Expose the port that the Uvicorn server will run on.
# This must match the port in the CMD instruction below.
RUN chown -R root:root /tmp

EXPOSE 8888

# The command to run when the container starts.
# This starts the Uvicorn server, making our API available.
#CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8888", "--log-level", "trace"]
#CMD ["sh", "-c", "echo 'Hello, World from Kubernetes!' && sleep 3600"]