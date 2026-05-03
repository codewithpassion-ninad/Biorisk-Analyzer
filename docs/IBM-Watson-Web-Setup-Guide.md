# IBM Watson Web Console Setup Guide
## ⚡ Quick & Easy Setup (Recommended for Hackathon)

Since CLI setup can be complex, here's the **fastest way** to get your IBM Watson credentials through the web console.

---

## 🎯 **Step-by-Step Web Setup**

### **Step 1: Create WatsonX.ai Instance**

1. **Go to WatsonX.ai Catalog:**
   - Visit: https://cloud.ibm.com/catalog/services/watsonx-ai
   - Or search "watsonx.ai" in IBM Cloud Catalog

2. **Configure Instance:**
   - **Service name:** `biorisk-watsonx` (or any name you prefer)
   - **Region:** Select `Dallas (us-south)` (recommended)
   - **Pricing plan:** 
     - **Lite** (Free) - 20,000 tokens/month - **RECOMMENDED FOR HACKATHON**
     - Standard - Pay as you go
   - **Resource group:** Default

3. **Click "Create"**
   - Wait 1-2 minutes for provisioning
   - You'll see "Service created successfully"

4. **Get API Key:**
   - After creation, click **"Manage"** in left sidebar
   - Click **"Access (IAM)"** tab
   - Click **"API keys"** 
   - Click **"Create an IBM Cloud API key"**
   - Name it: `biorisk-watsonx-key`
   - **IMPORTANT:** Copy and save the API key immediately (you can't see it again!)
   - This is your `IBM_CLOUD_API_KEY`

5. **Get Project ID:**
   - Go to: https://dataplatform.cloud.ibm.com/wx/home
   - Click **"Create a project"** or select existing project
   - Click **"Manage"** tab → **"General"**
   - Copy the **Project ID** (format: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`)
   - This is your `IBM_WATSONX_PROJECT_ID`

---

### **Step 2: Create Watson Discovery Instance**

1. **Go to Watson Discovery Catalog:**
   - Visit: https://cloud.ibm.com/catalog/services/watson-discovery
   - Or search "watson discovery" in IBM Cloud Catalog

2. **Configure Instance:**
   - **Service name:** `biorisk-discovery`
   - **Region:** `Dallas (us-south)` (same as WatsonX)
   - **Pricing plan:**
     - **Plus Trial** (Free 30 days) - **RECOMMENDED FOR HACKATHON**
     - Plus - $500/month
   - **Resource group:** Default

3. **Click "Create"**
   - Wait for provisioning

4. **Get Discovery Credentials:**
   - After creation, click **"Manage"** in left sidebar
   - You'll see:
     - **API Key** - Copy this (your `WATSON_DISCOVERY_API_KEY`)
     - **URL** - Copy this (your `WATSON_DISCOVERY_URL`)
       - Usually: `https://api.us-south.discovery.watson.cloud.ibm.com`

5. **Launch Discovery & Get Project ID:**
   - Click **"Launch Watson Discovery"** button
   - Click **"Create project"** or select existing
   - Name it: `BioRisk Medical Research`
   - After creation, click project name
   - Click **"Integrate and deploy"** → **"API Information"**
   - Copy the **Project ID**
   - This is your `DISCOVERY_PROJECT_ID`

---

## 📝 **Fill in Your .env File**

Once you have all credentials, update your `.env` file:

```env
# IBM Watson Configuration
IBM_CLOUD_API_KEY=paste_your_watsonx_api_key_here
IBM_WATSONX_PROJECT_ID=paste_your_watsonx_project_id_here
WATSON_DISCOVERY_API_KEY=paste_your_discovery_api_key_here
WATSON_DISCOVERY_URL=https://api.us-south.discovery.watson.cloud.ibm.com
DISCOVERY_PROJECT_ID=paste_your_discovery_project_id_here

# LLM Model Selection
LLM_MODEL_ID=ibm/granite-13b-chat-v2
```

---

## ✅ **Quick Verification Checklist**

Before proceeding, make sure you have:

- [ ] WatsonX.ai instance created
- [ ] IBM Cloud API Key copied (starts with `apikey-...`)
- [ ] WatsonX Project ID copied (UUID format)
- [ ] Watson Discovery instance created
- [ ] Discovery API Key copied
- [ ] Discovery URL copied
- [ ] Discovery Project ID copied
- [ ] All values pasted in `.env` file

---

## 🚀 **Alternative: Use IBM Cloud Dashboard**

If you prefer a visual approach:

1. **Go to Resource List:**
   - Visit: https://cloud.ibm.com/resources
   - You'll see all your services

2. **For Each Service:**
   - Click service name
   - Click "Manage" → "Access (IAM)" for API keys
   - Click "Service credentials" for detailed credentials

---

## 💡 **Pro Tips for Hackathon**

### **Free Tier Limits:**
- **WatsonX.ai Lite:** 20,000 tokens/month (enough for demo)
- **Discovery Plus Trial:** 30 days free (perfect for hackathon)

### **Cost Management:**
- Set up spending alerts: https://cloud.ibm.com/billing
- Monitor usage in real-time
- Free tier is sufficient for hackathon demo

### **Quick Test:**
Once credentials are in `.env`, test with:
```powershell
cd backend/ml-service
python -c "from utils.watson_client import WatsonClientManager; print('Watson client loaded successfully!')"
```

---

## 🐛 **Troubleshooting**

### **Issue: "API Key not working"**
- Make sure you copied the FULL key (starts with `apikey-`)
- No extra spaces or quotes in `.env` file
- Regenerate key if needed from IBM Cloud console

### **Issue: "Project ID not found"**
- Make sure you created a project in WatsonX Studio
- Project ID is different from instance ID
- Check: https://dataplatform.cloud.ibm.com/wx/home

### **Issue: "Discovery URL wrong"**
- URL depends on your region:
  - US South: `https://api.us-south.discovery.watson.cloud.ibm.com`
  - US East: `https://api.us-east.discovery.watson.cloud.ibm.com`
  - EU: `https://api.eu-de.discovery.watson.cloud.ibm.com`

---

## 📞 **Need Help?**

- **IBM Cloud Support:** https://cloud.ibm.com/unifiedsupport/supportcenter
- **Documentation:** https://cloud.ibm.com/docs/watsonx
- **Community:** https://community.ibm.com/community/user/watsonai/home

---

## 🎉 **You're Done!**

Once your `.env` is configured:

```powershell
# Install Watson packages
cd backend/ml-service
pip install ibm-watson ibm-watsonx-ai ibm-cloud-sdk-core langchain langchain-ibm

# Start the service
python main.py
```

**Your BioRisk Analyzer now uses real IBM Watson AI!** 🚀