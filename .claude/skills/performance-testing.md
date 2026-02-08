# Performance Testing & Load Testing

## Capabilities
- Load testing strategy and execution
- Performance benchmarking
- Stress testing and capacity planning
- Latency and throughput optimization
- Performance regression detection
- Scalability validation
- Bottleneck identification

## Analysis
Performance testing validates that systems meet performance requirements under expected and peak loads before production deployment. This skill establishes comprehensive testing strategies that identify performance bottlenecks, validate scalability, and prevent performance regressions. Load testing simulates realistic user traffic to measure throughput and latency under normal conditions. Stress testing pushes systems beyond normal capacity to identify breaking points and failure modes. Performance benchmarking establishes baseline metrics for comparison. Continuous performance testing in CI/CD pipelines catches regressions early. Proper performance testing reduces production incidents, improves user experience, and enables confident capacity planning.

## Implementation Guidelines

### Load Testing with K6

#### Basic Load Test Script
```javascript
// load-test.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 100 },   // Ramp up to 100 users
    { duration: '5m', target: 100 },   // Stay at 100 users
    { duration: '2m', target: 200 },   // Ramp up to 200 users
    { duration: '5m', target: 200 },   // Stay at 200 users
    { duration: '2m', target: 0 },     // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests < 500ms
    http_req_failed: ['rate<0.01'],    // Error rate < 1%
    errors: ['rate<0.01'],
  },
};

export default function () {
  // Create order
  const createOrderPayload = JSON.stringify({
    userId: `user-${__VU}`,
    items: [
      { productId: 'prod-123', quantity: 2 },
      { productId: 'prod-456', quantity: 1 },
    ],
    total: 99.99,
  });

  const createOrderRes = http.post(
    'https://api.example.com/orders',
    createOrderPayload,
    {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${__ENV.API_TOKEN}`,
      },
    }
  );

  // Validate response
  const createOrderSuccess = check(createOrderRes, {
    'create order status is 201': (r) => r.status === 201,
    'create order response time < 500ms': (r) => r.timings.duration < 500,
    'create order has orderId': (r) => JSON.parse(r.body).orderId !== undefined,
  });

  errorRate.add(!createOrderSuccess);

  if (createOrderSuccess) {
    const orderId = JSON.parse(createOrderRes.body).orderId;

    // Get order details
    const getOrderRes = http.get(
      `https://api.example.com/orders/${orderId}`,
      {
        headers: {
          'Authorization': `Bearer ${__ENV.API_TOKEN}`,
        },
      }
    );

    check(getOrderRes, {
      'get order status is 200': (r) => r.status === 200,
      'get order response time < 200ms': (r) => r.timings.duration < 200,
    });
  }

  sleep(1); // Think time between requests
}
```

#### Stress Test Configuration
```javascript
// stress-test.js
export const options = {
  stages: [
    { duration: '2m', target: 100 },    // Normal load
    { duration: '5m', target: 100 },
    { duration: '2m', target: 200 },    // Above normal
    { duration: '5m', target: 200 },
    { duration: '2m', target: 300 },    // Stress level
    { duration: '5m', target: 300 },
    { duration: '2m', target: 400 },    // Breaking point
    { duration: '5m', target: 400 },
    { duration: '10m', target: 0 },     // Recovery
  ],
  thresholds: {
    http_req_duration: ['p(99)<1000'],  // More lenient for stress test
    http_req_failed: ['rate<0.05'],     // Allow 5% error rate
  },
};
```

#### Spike Test Configuration
```javascript
// spike-test.js
export const options = {
  stages: [
    { duration: '10s', target: 100 },   // Normal load
    { duration: '1m', target: 100 },
    { duration: '10s', target: 1400 },  // Sudden spike
    { duration: '3m', target: 1400 },   // Sustained spike
    { duration: '10s', target: 100 },   // Drop back
    { duration: '3m', target: 100 },
    { duration: '10s', target: 0 },
  ],
};
```

### Running Load Tests

#### Local Execution
```bash
# Run load test
k6 run load-test.js

# Run with environment variables
k6 run -e API_TOKEN=$TOKEN load-test.js

# Run with custom VUs and duration
k6 run --vus 100 --duration 30s load-test.js

# Output results to InfluxDB
k6 run --out influxdb=http://localhost:8086/k6 load-test.js
```

#### Kubernetes CronJob for Scheduled Tests
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: performance-test
  namespace: testing
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: k6
            image: grafana/k6:latest
            args:
            - run
            - /scripts/load-test.js
            - --out
            - influxdb=http://influxdb:8086/k6
            env:
            - name: API_TOKEN
              valueFrom:
                secretKeyRef:
                  name: api-credentials
                  key: token
            volumeMounts:
            - name: test-scripts
              mountPath: /scripts
          volumes:
          - name: test-scripts
            configMap:
              name: k6-test-scripts
          restartPolicy: Never
```

### Performance Benchmarking

#### Baseline Metrics
```yaml
# Establish baseline performance metrics
Baseline Performance (100 concurrent users):
  Throughput: 1000 requests/second
  P50 Latency: 50ms
  P95 Latency: 200ms
  P99 Latency: 500ms
  Error Rate: <0.1%
  CPU Usage: 40%
  Memory Usage: 60%

Target Performance (200 concurrent users):
  Throughput: 2000 requests/second
  P50 Latency: 75ms
  P95 Latency: 300ms
  P99 Latency: 750ms
  Error Rate: <0.5%
  CPU Usage: 70%
  Memory Usage: 75%
```

#### Performance Test Report
```markdown
# Performance Test Report

**Date:** 2024-01-15
**Environment:** Staging
**Test Duration:** 15 minutes
**Peak Load:** 200 concurrent users

## Results Summary
| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Throughput | 2000 req/s | 1950 req/s | ✅ Pass |
| P95 Latency | <300ms | 285ms | ✅ Pass |
| P99 Latency | <750ms | 820ms | ❌ Fail |
| Error Rate | <0.5% | 0.3% | ✅ Pass |
| CPU Usage | <70% | 65% | ✅ Pass |
| Memory Usage | <75% | 72% | ✅ Pass |

## Bottlenecks Identified
1. Database connection pool exhaustion at peak load
2. Slow query on order history endpoint (>1s)
3. Cache miss rate higher than expected (40%)

## Recommendations
1. Increase database connection pool size from 25 to 50
2. Add index on orders.created_at column
3. Implement query result caching for order history
4. Consider read replicas for read-heavy endpoints

## Action Items
- [ ] Optimize database queries (Owner: Alice, Due: 2024-01-20)
- [ ] Increase connection pool (Owner: Bob, Due: 2024-01-18)
- [ ] Implement caching strategy (Owner: Charlie, Due: 2024-01-22)
```

### CI/CD Integration

#### GitHub Actions Performance Test
```yaml
name: Performance Test

on:
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM

jobs:
  performance-test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Deploy to test environment
      run: |
        kubectl apply -f k8s/test/

    - name: Wait for deployment
      run: |
        kubectl wait --for=condition=ready pod -l app=order-service -n test --timeout=300s

    - name: Run performance test
      run: |
        docker run --rm \
          -v $PWD/tests:/scripts \
          grafana/k6:latest \
          run /scripts/load-test.js \
          --out json=results.json

    - name: Analyze results
      run: |
        python scripts/analyze-performance.py results.json

    - name: Comment on PR
      if: github.event_name == 'pull_request'
      uses: actions/github-script@v6
      with:
        script: |
          const fs = require('fs');
          const results = JSON.parse(fs.readFileSync('results.json'));

          const comment = `
          ## Performance Test Results
          - Throughput: ${results.throughput} req/s
          - P95 Latency: ${results.p95_latency}ms
          - Error Rate: ${results.error_rate}%

          ${results.passed ? '✅ Performance targets met' : '❌ Performance regression detected'}
          `;

          github.rest.issues.createComment({
            issue_number: context.issue.number,
            owner: context.repo.owner,
            repo: context.repo.repo,
            body: comment
          });

    - name: Fail if regression
      run: |
        if [ "${{ steps.analyze.outputs.passed }}" != "true" ]; then
          echo "Performance regression detected"
          exit 1
        fi
```

### Monitoring Performance Tests

#### Grafana Dashboard
```yaml
# Performance Test Dashboard
Panels:
  - Request Rate (req/s)
  - Response Time (P50, P95, P99)
  - Error Rate (%)
  - Active Virtual Users
  - HTTP Status Codes Distribution
  - Request Duration Histogram
  - Throughput by Endpoint
  - Database Query Time
  - Cache Hit Rate
```

#### Prometheus Metrics
```yaml
# K6 exports metrics to Prometheus
- k6_http_reqs_total
- k6_http_req_duration_seconds
- k6_http_req_failed_total
- k6_vus (virtual users)
- k6_iterations_total
```

## Production Checklist
- [ ] Load test scenarios defined for critical user flows
- [ ] Performance baselines established
- [ ] Performance targets defined (SLOs)
- [ ] Load tests integrated into CI/CD pipeline
- [ ] Stress tests validate system breaking points
- [ ] Spike tests validate auto-scaling behavior
- [ ] Performance test results tracked over time
- [ ] Bottlenecks identified and documented
- [ ] Performance regression alerts configured
- [ ] Capacity planning based on test results
- [ ] Production-like test environment available
- [ ] Test data representative of production

## Anti-Patterns to Avoid
- ❌ Testing only in development environment
- ❌ No performance baselines (can't detect regressions)
- ❌ Testing with unrealistic data volumes
- ❌ Ignoring performance test failures
- ❌ No load testing before major releases
- ❌ Testing only happy paths (no error scenarios)
- ❌ Not testing auto-scaling behavior
- ❌ No monitoring during tests
- ❌ Testing with single user (no concurrency)
- ❌ No capacity planning based on results

## Integration with Project Architecture

### Test Scenarios
```yaml
# Critical user flows to test
Scenarios:
  1. User Registration and Login
     - Target: 100 req/s
     - P95 Latency: <500ms

  2. Browse Products and Search
     - Target: 500 req/s
     - P95 Latency: <200ms

  3. Add to Cart and Checkout
     - Target: 200 req/s
     - P95 Latency: <1000ms

  4. Order Creation and Payment
     - Target: 50 req/s
     - P95 Latency: <2000ms

  5. View Order History
     - Target: 300 req/s
     - P95 Latency: <300ms
```

### Performance Optimization Workflow
```
1. Run baseline performance test
2. Identify bottlenecks (slow queries, high CPU, etc.)
3. Implement optimizations
4. Run performance test again
5. Compare results with baseline
6. Repeat until targets met
```

### Capacity Planning
```yaml
# Use performance test results for capacity planning
Current Capacity:
  - 5 pods @ 100m CPU, 256Mi memory
  - Handles 1000 req/s at P95 <300ms

Projected Growth:
  - 50% traffic increase in 6 months
  - Need 1500 req/s capacity

Required Scaling:
  - 8 pods (60% increase)
  - Or optimize to handle 200 req/s per pod
  - Or implement caching to reduce load
```
