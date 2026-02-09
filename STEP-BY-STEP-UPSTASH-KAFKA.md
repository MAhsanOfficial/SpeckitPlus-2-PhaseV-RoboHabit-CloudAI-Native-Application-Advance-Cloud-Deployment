# 🚀 Upstash Kafka Setup - Step by Step

## Step 1: Upstash Console Mein Jao

1. Browser mein jao: **https://console.upstash.com**
2. Login karo (jo account aap ne Redis ke liye banaya tha)

## Step 2: Kafka Cluster Create Karo

1. **Left sidebar mein "Kafka" pe click karo**
2. **"Create Cluster" button pe click karo**
3. **Configuration select karo**:
   - **Name**: `phase-v-kafka` (kuch bhi naam de sakte ho)
   - **Region**: Apne paas wala select karo (e.g., `us-east-1`)
   - **Type**: **Free** (automatically selected hoga)
4. **"Create" button pe click karo**
5. **Wait karo** (1-2 minutes lagenge)

## Step 3: Credentials Copy Karo

Jab cluster ready ho jaye:

1. **Cluster pe click karo** (list mein)
2. **"Details" tab mein jao**
3. **Yeh 3 cheezain copy karo**:

   ```
   Bootstrap Endpoint: xxxxx-us1-kafka.upstash.io:9092
   Username: xxxxxxxxxxxxxxxxxxxxxxxxxx
   Password: xxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

4. **Notepad mein save kar lo** (abhi use karenge)

## Step 4: Test Connection (Optional)

Upstash console mein hi test kar sakte ho:
1. **"Topics" tab pe jao**
2. **"Create Topic" pe click karo**
3. **Name**: `test-topic`
4. **Create karo**

Agar topic create ho gaya, toh connection working hai! ✅

---

## ✅ Done!

Ab aap ke paas yeh credentials hain:
- ✅ Kafka Endpoint
- ✅ Kafka Username  
- ✅ Kafka Password

**Next**: Yeh credentials use karke Kubernetes mein configure karenge.
