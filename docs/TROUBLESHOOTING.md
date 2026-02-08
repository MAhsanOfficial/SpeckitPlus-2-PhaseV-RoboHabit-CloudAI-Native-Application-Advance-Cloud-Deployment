# Troubleshooting Guide: Cloud-Native Todo Chatbot

This guide helps diagnose and resolve common issues with the Phase V cloud-native todo chatbot system.

## Common Issues

### 1. Pods Not Starting

**Symptoms**: Pods stuck in `Pending`, `CrashLoopBackOff`, or `ImagePullBackOff` state.

**Diagnosis**:
```bash
kubectl get pods
kubectl describe pod <pod-name>
kubectl logs <pod-name>
```

**Solutions**:

**ImagePullBackOff**:
- Check image name and tag in deployment
- Verify registry credentials
- Ensure image exists in registry

**CrashLoopBackOff**:
- Check application logs: `kubectl logs <pod-name> -c chat-api`
- Check Dapr sidecar logs: `kubectl logs <pod-name> -c daprd`
- Verify environment variables
- Check database connectivity

**Pending**:
- Check resource availability: `kubectl describe node`
- Verify PVC status if using persistent volumes
- Check node selectors and taints

### 2. Dapr Sidecar Issues

**Symptoms**: Dapr sidecar not injecting, or sidecar failing to start.

**Diagnosis**:
```bash
kubectl get pods
kubectl logs <pod-name> -c daprd
dapr status -k
```

**Solutions**:

**Sidecar Not Injecting**:
- Verify Dapr annotations in deployment:
  ```yaml
  dapr.io/enabled: "true"
  dapr.io/app-id: "chat-api"
  dapr.io/app-port: "8000"
  ```
- Check Dapr installation: `dapr status -k`
- Reinstall Dapr if needed: `dapr uninstall -k && dapr init -k`

**Sidecar Failing**:
- Check Dapr component configuration
- Verify Kafka/Redis connectivity
- Check secret references

### 3. Event Publishing Failures

**Symptoms**: Events not reaching consumers, or publish errors in logs.

**Diagnosis**:
```bash
kubectl logs <pod-name> -c chat-api | grep "event_publish"
kubectl logs <pod-name> -c daprd | grep "pubsub"
kubectl get components
```

**Solutions**:

**Component Not Found**:
- Verify Dapr component exists: `kubectl get components`
- Check component name matches code: `redpanda-pubsub`
- Apply component: `kubectl apply -f k8s/dapr-components/`

**Kafka Connection Failed**:
- Check Redpanda/Kafka connectivity
- Verify broker addresses in component
- Check authentication credentials
- Test connection: `kubectl run -it --rm debug --image=busybox -- telnet redpanda 9092`

**Topic Not Found**:
- Create topics manually if auto-creation disabled
- Check topic naming in code vs Kafka

### 4. Database Connection Issues

**Symptoms**: Database connection errors, timeout errors.

**Diagnosis**:
```bash
kubectl logs <pod-name> | grep "database"
kubectl get secrets
```

**Solutions**:

**Connection Refused**:
- Verify database URL in environment variables
- Check database service is running
- Verify network policies allow connection
- Test connection: `kubectl run -it --rm debug --image=postgres:15 -- psql <connection-string>`

**Authentication Failed**:
- Verify database credentials in secrets
- Check secret mounting in deployment
- Ensure credentials are correct

**Connection Pool Exhausted**:
- Increase pool size in configuration
- Check for connection leaks in code
- Monitor active connections

### 5. High Memory Usage

**Symptoms**: Pods being OOMKilled, high memory consumption.

**Diagnosis**:
```bash
kubectl top pods
kubectl describe pod <pod-name>
```

**Solutions**:

**Memory Limit Too Low**:
- Increase memory limits in deployment
- Monitor actual usage and adjust accordingly

**Memory Leak**:
- Check application logs for errors
- Profile application with memory profiler
- Review code for unclosed connections or large object retention

**Dapr Sidecar Memory**:
- Adjust Dapr sidecar resources
- Reduce Dapr log level if excessive logging

### 6. Intent Parsing Failures

**Symptoms**: Chat messages not being understood, low confidence scores.

**Diagnosis**:
```bash
kubectl logs <pod-name> -c chat-api | grep "intent"
```

**Solutions**:

**spaCy Model Not Found**:
- Verify spaCy model downloaded in Docker image
- Check Dockerfile includes: `RUN python -m spacy download en_core_web_sm`
- Rebuild image if needed

**Claude API Errors**:
- Verify Anthropic API key in secrets
- Check API key is valid and has credits
- Review rate limits

**Low Confidence**:
- Review intent parsing rules
- Add more patterns to rule-based parser
- Adjust confidence threshold

### 7. Ingress Not Working

**Symptoms**: Cannot access services via ingress, 404 or 502 errors.

**Diagnosis**:
```bash
kubectl get ingress
kubectl describe ingress <ingress-name>
kubectl logs -n ingress-nginx <ingress-controller-pod>
```

**Solutions**:

**Ingress Not Created**:
- Verify ingress enabled in Helm values
- Check ingress class name matches cluster
- Apply ingress: `kubectl apply -f k8s/ingress.yaml`

**Backend Service Not Found**:
- Verify service exists: `kubectl get svc`
- Check service name matches ingress backend
- Verify service selector matches pod labels

**TLS Certificate Issues**:
- Check cert-manager installation
- Verify ClusterIssuer exists
- Check certificate status: `kubectl get certificate`

### 8. Autoscaling Not Working

**Symptoms**: HPA not scaling pods, or scaling incorrectly.

**Diagnosis**:
```bash
kubectl get hpa
kubectl describe hpa <hpa-name>
kubectl top pods
```

**Solutions**:

**Metrics Not Available**:
- Install metrics-server: `kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml`
- Verify metrics-server running: `kubectl get pods -n kube-system | grep metrics-server`

**HPA Not Scaling**:
- Check resource requests are set in deployment
- Verify CPU/memory thresholds are appropriate
- Check if pods are actually under load

**Scaling Too Aggressively**:
- Adjust scale-up/scale-down policies
- Increase stabilization window
- Adjust target utilization percentage

### 9. Monitoring Issues

**Symptoms**: Metrics not appearing in Prometheus/Grafana.

**Diagnosis**:
```bash
kubectl get servicemonitor
kubectl logs -n monitoring prometheus-<pod-name>
```

**Solutions**:

**ServiceMonitor Not Found**:
- Create ServiceMonitor for services
- Verify Prometheus operator installed
- Check label selectors match

**Metrics Endpoint Not Scraped**:
- Verify metrics endpoint exposed: `/metrics`
- Check Prometheus configuration
- Verify network policies allow scraping

**Grafana Dashboard Empty**:
- Import dashboard JSON
- Verify Prometheus data source configured
- Check time range in dashboard

## Debugging Commands

### Check All Resources
```bash
kubectl get all
kubectl get pods,svc,deploy,hpa,ingress
kubectl get components
kubectl get secrets
```

### View Logs
```bash
# Application logs
kubectl logs <pod-name> -c chat-api -f

# Dapr sidecar logs
kubectl logs <pod-name> -c daprd -f

# Previous container logs (if crashed)
kubectl logs <pod-name> -c chat-api --previous
```

### Execute Commands in Pod
```bash
kubectl exec -it <pod-name> -c chat-api -- /bin/sh
```

### Port Forward for Local Testing
```bash
kubectl port-forward svc/chat-api 8000:8000
kubectl port-forward svc/prometheus-grafana 3000:80
```

### Check Events
```bash
kubectl get events --sort-by='.lastTimestamp'
kubectl get events --field-selector involvedObject.name=<pod-name>
```

### Dapr Debugging
```bash
# Check Dapr status
dapr status -k

# View Dapr dashboard
dapr dashboard -k

# Check Dapr components
kubectl get components -o yaml
```

## Performance Optimization

### Database Query Optimization
- Add indexes for frequently queried fields
- Use connection pooling
- Implement query result caching
- Monitor slow queries

### Kafka Optimization
- Increase partition count for high-throughput topics
- Adjust consumer group configuration
- Enable compression (snappy)
- Monitor consumer lag

### Redis Optimization
- Set appropriate maxmemory and eviction policy
- Use connection pooling
- Monitor memory usage
- Enable persistence if needed

### Application Optimization
- Profile application with cProfile
- Optimize hot code paths
- Implement caching where appropriate
- Use async/await for I/O operations

## Getting Help

1. **Check Logs**: Always start with application and Dapr logs
2. **Review Documentation**: Consult deployment guide and API docs
3. **Dapr Documentation**: https://docs.dapr.io/
4. **Kubernetes Documentation**: https://kubernetes.io/docs/
5. **GitHub Issues**: Report bugs and issues

## Emergency Procedures

### Rollback Deployment
```bash
helm rollback cloud-todo-chatbot
```

### Scale Down Service
```bash
kubectl scale deployment chat-api --replicas=0
```

### Delete and Recreate Pod
```bash
kubectl delete pod <pod-name>
```

### Restart All Pods
```bash
kubectl rollout restart deployment chat-api
```

### Emergency Maintenance Mode
```bash
# Scale all services to 0
kubectl scale deployment --all --replicas=0

# Restore after maintenance
helm upgrade cloud-todo-chatbot ./helm/cloud-todo-chatbot
```
