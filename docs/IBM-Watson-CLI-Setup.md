# IBM Watson CLI Setup Guide for BioRisk Analyzer

Complete guide to set up IBM Watson services using the command line interface.

---

## 📋 **Prerequisites**

1. **IBM Cloud Account** (Free tier available)
   - Sign up: https://cloud.ibm.com/registration
   - Free tier includes: 20,000 API calls/month for Watson services

2. **IBM Cloud CLI**
   - Download: https://cloud.ibm.com/docs/cli?topic=cli-install-ibmcloud-cli
   - Or install via PowerShell:
   ```powershell
   iex (New-Object Net.WebClient).DownloadString('https://clis.cloud.ibm.com/install/powershell')
   ```

---

## 🚀 **Quick Setup (Automated)**

### **Option 1: Run the Setup Script**

```powershell
# Navigate to project root
cd c:\Users\OMEN\Desktop\BioRisk-Analyzer

# Run the automated setup script
.\scripts\setup-ibm-watson.ps1
```

The script will:
- ✅ Check IBM Cloud CLI installation
- ✅ Login to IBM Cloud
- ✅ Create WatsonX.ai instance
- ✅ Create Watson Discovery instance
- ✅ Generate API keys and credentials
- ✅ Create `.env` file with all configuration
- ✅ Ready to use!

---

## 🔧 **Manual Setup (Step-by-Step)**

### **Step 1: Install IBM Cloud CLI**

```powershell
# Install CLI
iex (New-Object Net.WebClient).DownloadString('https://clis.cloud.ibm.com/install/powershell')

# Verify installation
ibmcloud --version
```

### **Step 2: Login to IBM Cloud**

```powershell
# Login with your IBM Cloud credentials
ibmcloud login

# Or login with SSO
ibmcloud login --sso

# Or login with API key
ibmcloud login --apikey YOUR_API_KEY
```

### **Step 3: Target Resource Group**

```powershell
# List available resource groups
ibmcloud resource groups

# Target a resource group (usually "Default")
ibmcloud target -g Default
```

### **Step 4: Create WatsonX.ai Instance**

```powershell
# Create WatsonX.ai instance (Standard plan)
ibmcloud resource service-instance-create biorisk-watsonx pm-v1-standard us-south

# Verify creation
ibmcloud resource service-instances --service-name pm-v1
```

**Available Plans:**
- `lite` - Free tier (limited)
- `pm-v1-standard` - Standard plan (recommended)
- `pm-v1-professional` - Professional plan

### **Step 5: Create Watson Discovery Instance**

```powershell
# Create Watson Discovery instance (Plus plan)
ibmcloud resource service-instance-create biorisk-discovery discovery plus us-south

# Verify creation
ibmcloud resource service-instances --service-name discovery
```

**Available Plans:**
- `lite` - Free tier (limited)
- `plus` - Plus plan (recommended)
- `premium` - Premium plan

### **Step 6: Create Service Credentials**

```powershell
# Create credentials for WatsonX.ai
ibmcloud resource service-key-create biorisk-watsonx-key Manager --instance-name biorisk-watsonx

# Create credentials for Watson Discovery
ibmcloud resource service-key-create biorisk-discovery-key Manager --instance-name biorisk-discovery
```

### **Step 7: Retrieve API Keys**

```powershell
# Get WatsonX.ai credentials
ibmcloud resource service-key biorisk-watsonx-key --output json

# Get Watson Discovery credentials
ibmcloud resource service-key biorisk-discovery-key --output json
```

**Save these values:**
- `apikey` - Your API key
- `url` - Service endpoint URL

### **Step 8: Get Project IDs**

#### **WatsonX Project ID:**
1. Go to: https://dataplatform.cloud.ibm.com/wx/home
2. Create a new project or select existing
3. Click "Manage" → "General"
4. Copy the **Project ID**

#### **Discovery Project ID:**
1. Go to: https://cloud.ibm.com/resources
2. Find your Discovery instance
3. Click "Launch Watson Discovery"
4. Create a project
5. Copy the **Project ID** from project settings

### **Step 9: Configure Environment Variables**

Create or update `.env` file in project root:

```env
# IBM Watson Configuration
IBM_CLOUD_API_KEY=your_watsonx_api_key_here
IBM_WATSONX_PROJECT_ID=your_watsonx_project_id_here
WATSON_DISCOVERY_API_KEY=your_discovery_api_key_here
WATSON_DISCOVERY_URL=https://api.us-south.discovery.watson.cloud.ibm.com
DISCOVERY_PROJECT_ID=your_discovery_project_id_here

# LLM Model Selection
LLM_MODEL_ID=ibm/granite-13b-chat-v2
```

---

## 🎯 **Available Watson Models**

### **Foundation Models (WatsonX.ai):**

```bash
# List all available models
ibmcloud watsonx-ai models list

# Recommended models for BioRisk Analyzer:
- ibm/granite-13b-chat-v2        # Best for general chat and analysis
- ibm/granite-20b-multilingual   # Multilingual support
- meta-llama/llama-2-70b-chat    # High accuracy
- google/flan-ul2                # Good for Q&A
```

### **Model Selection in Code:**

Update `backend/ml-service/config.py`:
```python
llm_model_id: str = "ibm/granite-13b-chat-v2"  # Change this
```

---

## 📊 **Verify Setup**

### **Test WatsonX.ai Connection:**

```powershell
# Test API call
curl -X POST "https://us-south.ml.cloud.ibm.com/ml/v1/text/generation?version=2023-05-29" `
  -H "Authorization: Bearer YOUR_API_KEY" `
  -H "Content-Type: application/json" `
  -d '{
    "model_id": "ibm/granite-13b-chat-v2",
    "input": "Hello, Watson!",
    "parameters": {
      "max_new_tokens": 50
    }
  }'
```

### **Test Watson Discovery:**

```powershell
# List collections
curl -X GET "https://api.us-south.discovery.watson.cloud.ibm.com/v2/projects/YOUR_PROJECT_ID/collections?version=2023-03-31" `
  -H "Authorization: Bearer YOUR_API_KEY"
```

---

## 🔍 **Useful CLI Commands**

### **List Resources:**
```powershell
# List all service instances
ibmcloud resource service-instances

# List all service keys
ibmcloud resource service-keys

# List specific service
ibmcloud resource service-instances --service-name pm-v1
```

### **Manage Instances:**
```powershell
# Get instance details
ibmcloud resource service-instance biorisk-watsonx

# Update instance
ibmcloud resource service-instance-update biorisk-watsonx --service-plan-id NEW_PLAN_ID

# Delete instance
ibmcloud resource service-instance-delete biorisk-watsonx
```

### **Manage Credentials:**
```powershell
# List all keys for an instance
ibmcloud resource service-keys --instance-name biorisk-watsonx

# Delete a key
ibmcloud resource service-key-delete biorisk-watsonx-key

# Rotate credentials (delete old, create new)
ibmcloud resource service-key-delete biorisk-watsonx-key
ibmcloud resource service-key-create biorisk-watsonx-key-new Manager --instance-name biorisk-watsonx
```

---

## 💰 **Cost Management**

### **Free Tier Limits:**
- **WatsonX.ai Lite:** 20,000 tokens/month
- **Discovery Lite:** 1,000 queries/month, 1 collection

### **Monitor Usage:**
```powershell
# View billing information
ibmcloud billing account-usage

# View service usage
ibmcloud resource service-instance biorisk-watsonx --output json
```

### **Set Spending Alerts:**
1. Go to: https://cloud.ibm.com/billing
2. Click "Manage" → "Spending notifications"
3. Set threshold alerts

---

## 🐛 **Troubleshooting**

### **Issue: "Command not found: ibmcloud"**
```powershell
# Reinstall CLI
iex (New-Object Net.WebClient).DownloadString('https://clis.cloud.ibm.com/install/powershell')

# Add to PATH manually
$env:PATH += ";C:\Program Files\IBM\Cloud\bin"
```

### **Issue: "Authentication failed"**
```powershell
# Clear cached credentials
ibmcloud logout

# Login again
ibmcloud login --sso
```

### **Issue: "Service instance already exists"**
```powershell
# List existing instances
ibmcloud resource service-instances

# Use existing instance or delete and recreate
ibmcloud resource service-instance-delete OLD_INSTANCE_NAME
```

### **Issue: "Insufficient permissions"**
- Ensure you have "Manager" role in the resource group
- Contact IBM Cloud account administrator

---

## 📚 **Additional Resources**

### **Documentation:**
- IBM Cloud CLI: https://cloud.ibm.com/docs/cli
- WatsonX.ai: https://cloud.ibm.com/docs/watsonx
- Watson Discovery: https://cloud.ibm.com/docs/discovery-data
- Python SDK: https://github.com/IBM/ibm-watsonx-ai

### **Tutorials:**
- Getting Started: https://cloud.ibm.com/docs/watsonx?topic=watsonx-getting-started
- Foundation Models: https://dataplatform.cloud.ibm.com/docs/content/wsj/analyze-data/fm-models.html
- Discovery Setup: https://cloud.ibm.com/docs/discovery-data?topic=discovery-data-getting-started

### **Support:**
- IBM Cloud Support: https://cloud.ibm.com/unifiedsupport/supportcenter
- Community Forum: https://community.ibm.com/community/user/watsonai/home
- Stack Overflow: https://stackoverflow.com/questions/tagged/ibm-watson

---

## ✅ **Verification Checklist**

Before running your application, verify:

- [ ] IBM Cloud CLI installed and working
- [ ] Logged in to IBM Cloud
- [ ] WatsonX.ai instance created
- [ ] Watson Discovery instance created
- [ ] Service credentials generated
- [ ] API keys retrieved
- [ ] Project IDs obtained
- [ ] `.env` file configured
- [ ] Watson packages installed (`pip install -r requirements.txt`)
- [ ] Test API calls successful

---

## 🎉 **You're Ready!**

Once setup is complete:

```powershell
# Start the ML service
cd backend/ml-service
python main.py
```

Your BioRisk Analyzer will now use **real IBM Watson AI** for:
- 🧪 Toxicity predictions (Granite 13B model)
- 💊 Drug interaction research (Watson Discovery)
- 📊 Adverse event analysis (Watson Discovery)
- 🤖 Natural language explanations (Foundation models)

**Enjoy your production-grade AI system!** 🚀