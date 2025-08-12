# Install Google Cloud CLI on Raspberry Pi

## Prerequisites
- Raspberry Pi running Raspberry Pi OS (Debian-based)
- Internet connection

## Installation Steps

### 1. Update System
```bash
sudo apt update && sudo apt upgrade -y
```

### 2. Install Required Dependencies
```bash
sudo apt install curl apt-transport-https ca-certificates gnupg -y
```

### 3. Add Google Cloud SDK Repository
```bash
# Add Google Cloud public key
curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo gpg --dearmor -o /usr/share/keyrings/cloud.google.gpg

# Add repository
echo "deb [signed-by=/usr/share/keyrings/cloud.google.gpg] https://packages.cloud.google.com/apt cloud-sdk main" | sudo tee -a /etc/apt/sources.list.d/google-cloud-sdk.list
```

### 4. Install Google Cloud CLI
```bash
sudo apt update
sudo apt install google-cloud-cli -y
```

### 5. Initialize and Authenticate
```bash
# Initialize gcloud
gcloud init

# Set up application default credentials
gcloud auth application-default login
```

### 6. Verify Installation
```bash
gcloud version
gcloud config list
```

## Troubleshooting

### Python Virtual Environment Conflict
If you get an error like "gcloud failed to load" when using gcloud in a virtual environment:

**Solution 1: Deactivate virtual environment**
```bash
deactivate
gcloud init
```

**Solution 2: Set system Python for gcloud**
```bash
export CLOUDSDK_PYTHON=/usr/bin/python3
gcloud init
```

**Solution 3: Add to your shell profile (permanent fix)**
```bash
echo 'export CLOUDSDK_PYTHON=/usr/bin/python3' >> ~/.bashrc
source ~/.bashrc
```

## Done!
Your Raspberry Pi is now ready to use Google Cloud services. 