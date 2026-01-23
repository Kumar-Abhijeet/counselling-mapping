# Counselling Team Management System

A comprehensive Streamlit application for managing counselling team operations with Google Sheets integration.

## Features

### 📋 5 Form Types
1. **New Joinee Form** - Onboard new team members
2. **Team Shifting Form** - Track internal transfers
3. **Team Leave Form** - Manage leave requests
4. **Team Rejoining Form** - Handle returns from leave
5. **Team Resign Form** - Process resignations/terminations

### 🔧 Key Capabilities
- Real-time Google Sheets integration
- Dynamic category dropdown from spreadsheet
- Approval workflow (Pending/Yes/No)
- Analytics dashboard with charts
- Form validation with error handling

## 🚀 Deployment Guide

### Option 1: Streamlit Cloud (Recommended - Free)

1. **Fork/Clone this repository to your GitHub**

2. **Go to [Streamlit Cloud](https://streamlit.io/cloud)**
   - Sign in with GitHub
   - Click "New app"

3. **Configure the app:**
   - Repository: `your-username/counselling-team-app`
   - Branch: `main`
   - Main file path: `counselling_team_app.py`

4. **Add Secrets (Important!):**
   - Go to App Settings → Secrets
   - Add your Google credentials JSON:
   ```toml
   [gcp_service_account]
   type = "service_account"
   project_id = "your-project-id"
   private_key_id = "your-key-id"
   private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
   client_email = "your-service-account@project.iam.gserviceaccount.com"
   client_id = "123456789"
   auth_uri = "https://accounts.google.com/o/oauth2/auth"
   token_uri = "https://oauth2.googleapis.com/token"
   auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
   client_x509_cert_url = "https://www.googleapis.com/robot/v1/metadata/x509/..."
   ```

5. **Click Deploy!**

### Option 2: GitHub Pages + Streamlit Cloud

Not directly supported, but you can link from a GitHub Pages site to your Streamlit Cloud app.

### Option 3: Self-Hosted (Docker)

```bash
docker build -t counselling-app .
docker run -p 8501:8501 counselling-app
```

## 📁 Project Structure

```
counselling-team-app/
├── counselling_team_app.py      # Main Streamlit app
├── counselling_team_module.py   # Core module (Airflow compatible)
├── requirements.txt             # Python dependencies
├── .streamlit/
│   ├── config.toml             # Streamlit config
│   └── secrets.toml            # Local secrets (DO NOT COMMIT)
├── .gitignore                  # Git ignore file
└── README.md                   # This file
```

## 🔐 Security Setup

### Google Sheets Credentials

1. **Create a Google Cloud Project:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project

2. **Enable APIs:**
   - Enable "Google Sheets API"
   - Enable "Google Drive API"

3. **Create Service Account:**
   - Go to IAM & Admin → Service Accounts
   - Create a new service account
   - Download JSON key file

4. **Share your Google Sheet:**
   - Open your "Counselling Mapping Data" spreadsheet
   - Share it with the service account email (found in JSON)
   - Give "Editor" permissions

### For Streamlit Cloud:
- Add credentials to Streamlit Secrets (Settings → Secrets)
- Never commit credentials to GitHub!

### For Local Development:
- Create `.streamlit/secrets.toml` with your credentials
- Add `secrets.toml` to `.gitignore`

## 🛠️ Local Development

```bash
# Clone the repository
git clone https://github.com/your-username/counselling-team-app.git
cd counselling-team-app

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Create secrets file
mkdir .streamlit
# Add your credentials to .streamlit/secrets.toml

# Run the app
streamlit run counselling_team_app.py
```

## 📊 Google Sheet Structure

The app expects a spreadsheet named "Counselling Mapping Data" with these sheets:

| Sheet Name | Purpose |
|------------|---------|
| Category Dropdown | List of categories (Column A) |
| New Joinee Responses | New joinee form data |
| Team Shifting Responses | Team shifting form data |
| Team Leave Responses | Team leave form data |
| Team Rejoining Responses | Team rejoining form data |
| Team Resign Responses | Team resign form data |

## 🔄 Airflow Integration

The `counselling_team_module.py` can be used standalone with Apache Airflow:

```python
from counselling_team_module import new_joinee_task

result = new_joinee_task(
    email="employee@example.com",
    ameyo_id="12345",
    doj=date.today(),
    category="Sales",
    associate_manager_id="MGR001",
    employee_type="Inhouse",
    team_manager="Manager Name"
)
```

## 📝 License

MIT License

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request
