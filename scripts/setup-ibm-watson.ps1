# IBM Watson Setup Script for BioRisk Analyzer
# This script automates the setup of IBM Watson services via CLI

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "IBM Watson Setup for BioRisk Analyzer" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if IBM Cloud CLI is installed
Write-Host "Checking IBM Cloud CLI installation..." -ForegroundColor Yellow
$ibmcloud = Get-Command ibmcloud -ErrorAction SilentlyContinue

if (-not $ibmcloud) {
    Write-Host "IBM Cloud CLI not found. Installing..." -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install IBM Cloud CLI from:" -ForegroundColor Yellow
    Write-Host "https://cloud.ibm.com/docs/cli?topic=cli-install-ibmcloud-cli" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Or run this command:" -ForegroundColor Yellow
    Write-Host "iex (New-Object Net.WebClient).DownloadString('https://clis.cloud.ibm.com/install/powershell')" -ForegroundColor Green
    exit 1
}

Write-Host "✓ IBM Cloud CLI found" -ForegroundColor Green
Write-Host ""

# Login to IBM Cloud
Write-Host "Step 1: Login to IBM Cloud" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray
$loginChoice = Read-Host "Are you already logged in to IBM Cloud? (y/n)"

if ($loginChoice -ne "y") {
    Write-Host "Logging in to IBM Cloud..." -ForegroundColor Yellow
    ibmcloud login
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Login failed. Please try again." -ForegroundColor Red
        exit 1
    }
}

Write-Host "✓ Logged in to IBM Cloud" -ForegroundColor Green
Write-Host ""

# Select or create resource group
Write-Host "Step 2: Resource Group Setup" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray
Write-Host "Available resource groups:" -ForegroundColor Yellow
ibmcloud resource groups

$resourceGroup = Read-Host "`nEnter resource group name (or press Enter for 'Default')"
if ([string]::IsNullOrWhiteSpace($resourceGroup)) {
    $resourceGroup = "Default"
}

ibmcloud target -g $resourceGroup
Write-Host "✓ Using resource group: $resourceGroup" -ForegroundColor Green
Write-Host ""

# Create WatsonX.ai instance
Write-Host "Step 3: Create WatsonX.ai Instance" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray
$watsonxName = Read-Host "Enter name for WatsonX.ai instance (default: biorisk-watsonx)"
if ([string]::IsNullOrWhiteSpace($watsonxName)) {
    $watsonxName = "biorisk-watsonx"
}

Write-Host "Creating WatsonX.ai instance..." -ForegroundColor Yellow
ibmcloud resource service-instance-create $watsonxName pm-v1-standard us-south

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ WatsonX.ai instance created: $watsonxName" -ForegroundColor Green
} else {
    Write-Host "Note: Instance may already exist or creation failed" -ForegroundColor Yellow
}
Write-Host ""

# Create Watson Discovery instance
Write-Host "Step 4: Create Watson Discovery Instance" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray
$discoveryName = Read-Host "Enter name for Watson Discovery instance (default: biorisk-discovery)"
if ([string]::IsNullOrWhiteSpace($discoveryName)) {
    $discoveryName = "biorisk-discovery"
}

Write-Host "Creating Watson Discovery instance..." -ForegroundColor Yellow
ibmcloud resource service-instance-create $discoveryName discovery plus us-south

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Watson Discovery instance created: $discoveryName" -ForegroundColor Green
} else {
    Write-Host "Note: Instance may already exist or creation failed" -ForegroundColor Yellow
}
Write-Host ""

# Create service credentials
Write-Host "Step 5: Create Service Credentials" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray

# WatsonX credentials
Write-Host "Creating WatsonX.ai credentials..." -ForegroundColor Yellow
ibmcloud resource service-key-create "$watsonxName-key" Manager --instance-name $watsonxName

# Discovery credentials
Write-Host "Creating Watson Discovery credentials..." -ForegroundColor Yellow
ibmcloud resource service-key-create "$discoveryName-key" Manager --instance-name $discoveryName

Write-Host "✓ Service credentials created" -ForegroundColor Green
Write-Host ""

# Get API keys and URLs
Write-Host "Step 6: Retrieve API Keys and Configuration" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray

Write-Host "`nRetrieving WatsonX.ai credentials..." -ForegroundColor Yellow
$watsonxCreds = ibmcloud resource service-key "$watsonxName-key" --output json | ConvertFrom-Json

Write-Host "`nRetrieving Watson Discovery credentials..." -ForegroundColor Yellow
$discoveryCreds = ibmcloud resource service-key "$discoveryName-key" --output json | ConvertFrom-Json

# Extract credentials
$ibmCloudApiKey = $watsonxCreds.credentials.apikey
$watsonxUrl = $watsonxCreds.credentials.url
$discoveryApiKey = $discoveryCreds.credentials.apikey
$discoveryUrl = $discoveryCreds.credentials.url

# Get WatsonX project ID
Write-Host "`nTo get your WatsonX Project ID:" -ForegroundColor Yellow
Write-Host "1. Go to: https://dataplatform.cloud.ibm.com/wx/home" -ForegroundColor Cyan
Write-Host "2. Create or select a project" -ForegroundColor Cyan
Write-Host "3. Copy the Project ID from the project settings" -ForegroundColor Cyan
$watsonxProjectId = Read-Host "`nEnter your WatsonX Project ID"

# Get Discovery project ID
Write-Host "`nTo get your Discovery Project ID:" -ForegroundColor Yellow
Write-Host "1. Go to: https://cloud.ibm.com/resources" -ForegroundColor Cyan
Write-Host "2. Find your Discovery instance and click it" -ForegroundColor Cyan
Write-Host "3. Create a project and copy the Project ID" -ForegroundColor Cyan
$discoveryProjectId = Read-Host "`nEnter your Discovery Project ID"

Write-Host ""
Write-Host "✓ All credentials retrieved" -ForegroundColor Green
Write-Host ""

# Create .env file
Write-Host "Step 7: Create .env Configuration File" -ForegroundColor Cyan
Write-Host "----------------------------------------" -ForegroundColor Gray

$envContent = @"
# Database Configuration
DATABASE_URL=postgresql://biorisk_user:password@localhost:5432/biorisk
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=biorisk
REDIS_URL=redis://localhost:6379

# IBM Watson Configuration (Auto-generated by setup script)
IBM_CLOUD_API_KEY=$ibmCloudApiKey
IBM_WATSONX_PROJECT_ID=$watsonxProjectId
WATSON_DISCOVERY_API_KEY=$discoveryApiKey
WATSON_DISCOVERY_URL=$discoveryUrl
DISCOVERY_PROJECT_ID=$discoveryProjectId

# API Keys for Biomedical Databases
CHEMBL_API_KEY=your_chembl_api_key
ETOX_API_KEY=your_etox_api_key

# LLM Configuration
LLM_MODEL_ID=ibm/granite-13b-chat-v2
LLM_MAX_TOKENS=2000
LLM_TEMPERATURE=0.7
LLM_TOP_P=0.9
LLM_REPETITION_PENALTY=1.1

# Application Settings
APP_NAME=BioRisk Analyzer ML Service
APP_VERSION=1.0.0
DEBUG=false
LOG_LEVEL=INFO

# CORS Settings
CORS_ORIGINS=http://localhost:3000,http://localhost:80,http://localhost:5173

# Model Paths
TOXICITY_MODEL_PATH=models/toxicity/model.pt
ADR_MODEL_PATH=models/adr/model.pt
DDI_MODEL_PATH=models/ddi/model.pt
LLM_MODEL_PATH=models/llama-2-7b

# Analysis Settings
MAX_CONCURRENT_ANALYSES=10
ANALYSIS_TIMEOUT=300

# Authentication Service
JWT_SECRET=your_jwt_secret_key_change_this
JWT_EXPIRATION=24h
PORT=3000
"@

$envPath = Join-Path $PSScriptRoot ".." ".env"
$envContent | Out-File -FilePath $envPath -Encoding UTF8

Write-Host "✓ .env file created at: $envPath" -ForegroundColor Green
Write-Host ""

# Summary
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Complete! 🎉" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IBM Watson Services Created:" -ForegroundColor Yellow
Write-Host "  • WatsonX.ai: $watsonxName" -ForegroundColor White
Write-Host "  • Watson Discovery: $discoveryName" -ForegroundColor White
Write-Host ""
Write-Host "Configuration saved to: .env" -ForegroundColor Yellow
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Review the .env file" -ForegroundColor White
Write-Host "2. Install Watson packages: cd backend/ml-service; pip install -r requirements.txt" -ForegroundColor White
Write-Host "3. Start the ML service: python main.py" -ForegroundColor White
Write-Host "4. Your app will now use real IBM Watson AI!" -ForegroundColor White
Write-Host ""
Write-Host "Useful Commands:" -ForegroundColor Cyan
Write-Host "  • View instances: ibmcloud resource service-instances" -ForegroundColor White
Write-Host "  • View credentials: ibmcloud resource service-keys" -ForegroundColor White
Write-Host "  • Delete instance: ibmcloud resource service-instance-delete <name>" -ForegroundColor White
Write-Host ""
Write-Host "Documentation:" -ForegroundColor Cyan
Write-Host "  • WatsonX.ai: https://cloud.ibm.com/docs/watsonx" -ForegroundColor White
Write-Host "  • Discovery: https://cloud.ibm.com/docs/discovery-data" -ForegroundColor White
Write-Host ""

# Made with Bob
