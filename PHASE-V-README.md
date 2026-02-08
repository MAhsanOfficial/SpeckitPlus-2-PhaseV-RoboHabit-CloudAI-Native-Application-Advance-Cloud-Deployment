# 🚀 Phase V - Quick Start

**3 Simple Steps to Deploy Phase V!**

---

## ⚡ Quick Start (5 Minutes)

### **Step 1: Start Docker Desktop**
```
Windows Start Menu → Docker Desktop → Open
Wait until green whale icon appears (2-3 minutes)
```

### **Step 2: Get Redpanda Credentials**
```
1. Go to: https://redpanda.com/try-redpanda
2. Sign up (free 30-day trial)
3. Create cluster (AWS, us-east-1, smallest size)
4. Copy from "Connect" tab:
   - Bootstrap Server: seed-xxx.cloud.redpanda.com:9092
   - Username: xxxxx
   - Password: xxxxx
```

### **Step 3: Run Deployment**
```
Double-click: DEPLOY-PHASE-V.bat
```

**That's it!** Script will automatically:
- ✅ Start Minikube
- ✅ Install Dapr
- ✅ Build Docker images
- ✅ Deploy all services
- ✅ Verify deployment

---

## 📁 Files Created

| File | Purpose |
|------|---------|
| `DEPLOY-PHASE-V.bat` | **One-click deployment** (double-click this!) |
| `DEPLOY-PHASE-V.ps1` | PowerShell deployment script |
| `VERIFY-PHASE-V.ps1` | Verification script |
| `PHASE-V-DEPLOYMENT-GUIDE.md` | Complete documentation |

---

## 🆓 FREE Alternative

Don't want to pay for Redpanda Cloud?

**Use Upstash (100% FREE forever)**:
```bash
./deploy-to-upstash-free.sh
```

Benefits:
- ✅ No credit card
- ✅ 10,000 messages/day
- ✅ Production-ready

---

## ✅ Verify Deployment

After deployment:
```powershell
.\VERIFY-PHASE-V.ps1
```

Expected: `🎉 All Checks Passed!`

---

## 🧪 Test Application

```powershell
# Port forward
kubectl port-forward svc/chat-api 8000:8000

# Test (new terminal)
curl http://localhost:8000/health/live
```

---

## 📊 What's Deployed

Phase V includes:
- ✅ 4 Microservices (chat-api, notification, recurring-task, audit-log)
- ✅ Event-driven architecture (Kafka/Redpanda)
- ✅ Dapr for infrastructure abstraction
- ✅ Kubernetes orchestration (Minikube)
- ✅ Helm charts for deployment
- ✅ Production-ready configuration

---

## 🐛 Troubleshooting

**Pods not starting?**
```powershell
kubectl logs POD_NAME -c chat-api
kubectl logs POD_NAME -c daprd
```

**Need to restart?**
```powershell
kubectl rollout restart deployment chat-api
```

**Full guide**: See `PHASE-V-DEPLOYMENT-GUIDE.md`

---

## 💰 Cost

**Redpanda Cloud**: $100-300/month (after 30-day trial)
**Upstash**: FREE forever ✅

---

## 📞 Need Help?

1. Read: `PHASE-V-DEPLOYMENT-GUIDE.md`
2. Run: `.\VERIFY-PHASE-V.ps1`
3. Check logs: `kubectl logs -l app=chat-api -f`

---

**Ready? Double-click `DEPLOY-PHASE-V.bat` to start!** 🚀
