#!/bin/bash
# MinIO bucket initialization script
# Run once to create required buckets

mc alias set local http://minio:9000 minioadmin minioadmin
mc mb --ignore-existing local/docflow-documents
mc mb --ignore-existing local/docflow-results
mc policy set download local/docflow-results
echo "MinIO buckets initialized: docflow-documents, docflow-results"
