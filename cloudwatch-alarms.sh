#!/bin/bash

# High CPU Alarm (API Pods)
aws cloudwatch put-metric-alarm \
  --alarm-name profai-api-high-cpu \
  --alarm-description "Alert when API CPU exceeds 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/EKS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

# High CPU Alarm (Worker Pods)
aws cloudwatch put-metric-alarm \
  --alarm-name profai-worker-high-cpu \
  --alarm-description "Alert when Worker CPU exceeds 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/EKS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

# High Memory Alarm
aws cloudwatch put-metric-alarm \
  --alarm-name profai-high-memory \
  --alarm-description "Alert when memory exceeds 85%" \
  --metric-name MemoryUtilization \
  --namespace AWS/EKS \
  --statistic Average \
  --period 300 \
  --threshold 85 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

echo "✅ CloudWatch alarms created"
