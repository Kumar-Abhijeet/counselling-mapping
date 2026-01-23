import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import json
import re

# ========================== PAGE CONFIG ==========================
st.set_page_config(
    page_title="Counselling Team Management",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========================== CUSTOM CSS ==========================
st.markdown("""
<style>
    /* Main container styling */
    .main {
        padding: 0rem 1rem;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
    }
    
    .main-header h1 {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }
    
    /* Card styling */
    .form-card {
        background: white;
        padding: 2rem;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        margin-bottom: 1.5rem;
        border-left: 5px solid #667eea;
    }
    
    /* Form header */
    .form-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 1.5rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #f0f2f6;
    }
    
    /* Success message */
    .success-box {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
        font-weight: 600;
        margin: 1rem 0;
    }
    
    /* Error message */
    .error-box {
        background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 10px;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        width: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }
    
    /* Input field styling */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > select,
    .stDateInput > div > div > input {
        border-radius: 10px;
        border: 2px solid #e0e0e0;
        padding: 0.5rem 1rem;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2);
    }
    
    /* Metric cards */
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        text-align: center;
        transition: transform 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .metric-label {
        color: #666;
        font-size: 1rem;
        margin-top: 0.5rem;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: white;
        border-radius: 10px;
        padding: 10px 20px;
        font-weight: 600;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    /* Hide streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Divider */
    .divider {
        height: 2px;
        background: linear-gradient(90deg, #667eea, #764ba2, #667eea);
        margin: 2rem 0;
        border-radius: 2px;
    }
    
    /* Info cards on home */
    .info-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        border-left: 4px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

# ========================== GOOGLE SHEETS CONFIG ==========================
SPREADSHEET_NAME = "Counselling Mapping Data"
SCOPES = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']

# For local development - update this path
CREDENTIALS_FILE = r'C:\PW Workspace\abhijeet-ba-b12d60a61d7f.json'

# Sheet names for each form
SHEETS = {
    'new_joinee': 'New Joinee Responses',
    'team_shifting': 'Team Shifting Responses',
    'team_leave': 'Team Leave Responses',
    'team_rejoining': 'Team Rejoining Responses',
    'team_resign': 'Team Resign Responses',
    'category_dropdown': 'Category Dropdown'
}

# ========================== HELPER FUNCTIONS ==========================

def get_google_sheets_client():
    """Initialize Google Sheets client - supports both local and Streamlit Cloud"""
    try:
        # First, try Streamlit Cloud secrets
        if hasattr(st, 'secrets') and 'gcp_service_account' in st.secrets:
            from google.oauth2.service_account import Credentials
            credentials = Credentials.from_service_account_info(
                st.secrets["gcp_service_account"],
                scopes=SCOPES
            )
            client = gspread.authorize(credentials)
            return client
        else:
            # Fall back to local credentials file
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                CREDENTIALS_FILE, SCOPES
            )
            client = gspread.authorize(creds)
            return client
    except Exception as e:
        st.error(f"Failed to connect to Google Sheets: {str(e)}")
        return None

def get_or_create_spreadsheet(client):
    """Get or create the main spreadsheet"""
    try:
        spreadsheet = client.open(SPREADSHEET_NAME)
    except gspread.SpreadsheetNotFound:
        spreadsheet = client.create(SPREADSHEET_NAME)
    return spreadsheet

def get_or_create_sheet(spreadsheet, sheet_name, headers):
    """Get or create a sheet with headers"""
    try:
        sheet = spreadsheet.worksheet(sheet_name)
    except gspread.WorksheetNotFound:
        sheet = spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=20)
        sheet.append_row(headers)
    return sheet

def append_to_sheet(sheet_key, data):
    """Append data to a specific sheet"""
    try:
        client = get_google_sheets_client()
        if client:
            spreadsheet = get_or_create_spreadsheet(client)
            
            headers_map = {
                'new_joinee': ['Timestamp', 'Employee Email ID', 'Employee Calling ID (Ameyo)', 
                              'Date of Joining', 'Category', 'Associate Manager ID', 
                              'Employee Type', "Team's Manager", 'Approval Status'],
                'team_shifting': ['Timestamp', 'Employee Calling ID (Ameyo)', 'Previous Category',
                                 'Current Category', 'Previous Associate Manager ID', 
                                 'Current Associate Manager ID', 'Previous Manager', 
                                 'Current Manager', 'Previous Employee Type', 
                                 'Movement Date', 'Training Start Date', 'Training End Date', 'Approval Status'],
                'team_leave': ['Timestamp', 'Employee Calling ID (Ameyo)', 'Current Category',
                              'Current Associate Manager ID', 'Current Manager', 'Leave Type',
                              'Leave Start Date', 'Expected Return Date', 'Approval Status'],
                'team_rejoining': ['Timestamp', 'Employee Calling ID (Ameyo)', 'Previous Category',
                                  'Current Category', 'Previous Associate Manager ID',
                                  'Current Associate Manager ID', 'Previous Manager',
                                  'Current Manager', 'Previous Employee Type', 'Rejoining Date', 'Approval Status'],
                'team_resign': ['Timestamp', 'Employee Calling ID (Ameyo)', 'Associate Manager ID',
                               'Category', 'Employee Type', "Team's Manager", 'Deactivation Type',
                               'Resignation Date', 'LWD', 'Notice Period Tenure', 
                               'Approval Status', 'Training Period (days)']
            }
            
            sheet = get_or_create_sheet(spreadsheet, SHEETS[sheet_key], headers_map[sheet_key])
            sheet.append_row(data)
            return True
    except Exception as e:
        st.error(f"❌ Error saving to Google Sheets: {str(e)}")
        return False
    return False

def get_all_data(sheet_key):
    """Get all data from a specific sheet"""
    try:
        client = get_google_sheets_client()
        if client:
            spreadsheet = get_or_create_spreadsheet(client)
            sheet = spreadsheet.worksheet(SHEETS[sheet_key])
            data = sheet.get_all_records()
            return pd.DataFrame(data)
    except Exception as e:
        return pd.DataFrame()

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_categories_from_sheet():
    """Fetch categories from Google Sheets 'Category Dropdown' sheet"""
    try:
        client = get_google_sheets_client()
        if client:
            spreadsheet = get_or_create_spreadsheet(client)
            try:
                sheet = spreadsheet.worksheet('Category Dropdown')
                # Get all values from first column (assuming categories are in column A)
                categories = sheet.col_values(1)
                # Filter out empty values and header if present
                categories = [cat.strip() for cat in categories if cat and cat.strip()]
                if categories:
                    return ["Select Category"] + categories
            except gspread.WorksheetNotFound:
                pass
    except Exception as e:
        pass
    # Return default if sheet not found or error
    return ["Select Category", "No categories found - Add to 'Category Dropdown' sheet"]

# ========================== VALIDATION FUNCTIONS ==========================

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_ameyo_id(ameyo_id):
    """Validate Ameyo ID (numeric only)"""
    return ameyo_id.isdigit() and len(ameyo_id) >= 4

def validate_required(value):
    """Check if field is not empty"""
    return bool(value and str(value).strip())

# ========================== DROPDOWN OPTIONS ==========================

# Categories will be fetched from Google Sheets 'Category Dropdown' sheet
def get_categories():
    """Get categories - fetched from sheet or cached"""
    return get_categories_from_sheet()

EMPLOYEE_TYPES = [
    "Select Employee Type",
    "Inhouse",
    "BPO",
    "GIG"
]

DEACTIVATION_TYPES = [
    "Select Deactivation Type",
    "Resigned",
    "Terminated"
]

LEAVE_TYPES = [
    "Select Leave Type",
    "Maternity Leave",
    "Medical Leave",
    "Personal Leave",
    "Study Leave",
    "Other"
]

# Approval options
APPROVAL_OPTIONS = [
    "Pending",
    "Yes",
    "No"
]

# ========================== FORM COMPONENTS ==========================

def render_header():
    """Render main header"""
    st.markdown("""
    <div class="main-header">
        <h1>🎯 Counselling Team Management System</h1>
        <p>Streamlined management of team movements, joinings, and transitions</p>
    </div>
    """, unsafe_allow_html=True)

def render_new_joinee_form():
    """Render New Joinee Form"""
    st.markdown('<div class="form-header">👤 New Joinee Form</div>', unsafe_allow_html=True)
    
    # Get categories from sheet
    categories = get_categories()
    
    col1, col2 = st.columns(2)
    
    with col1:
        email = st.text_input("📧 Employee Email ID *", placeholder="employee@company.com", key="nj_email")
        ameyo_id = st.text_input("🆔 Employee Calling ID (Ameyo) *", placeholder="Enter Ameyo ID (numeric)", key="nj_ameyo")
        doj = st.date_input("📅 Date of Joining (DOJ) *", key="nj_doj")
        category = st.selectbox("📂 Category To Be Aligned *", categories, key="nj_category")
    
    with col2:
        associate_manager = st.text_input("👨‍💼 Associate Manager ID *", placeholder="Manager ID", key="nj_manager_id")
        employee_type = st.selectbox("💼 Employee Type *", EMPLOYEE_TYPES, key="nj_emp_type")
        team_manager = st.text_input("👔 Team's Manager *", placeholder="Team Manager Name", key="nj_team_manager")
        approval_status = st.selectbox("✅ Approval Status", APPROVAL_OPTIONS, key="nj_approval", 
                                       help="Default: Pending - Manager will approve later")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("✅ Submit New Joinee Form", key="submit_nj"):
        errors = []
        if not validate_email(email):
            errors.append("Please enter a valid email address")
        if not validate_ameyo_id(ameyo_id):
            errors.append("Ameyo ID must be numeric and at least 4 digits")
        if category == "Select Category":
            errors.append("Please select a category")
        if not validate_required(associate_manager):
            errors.append("Associate Manager ID is required")
        if employee_type == "Select Employee Type":
            errors.append("Please select an employee type")
        if not validate_required(team_manager):
            errors.append("Team Manager is required")
        
        if errors:
            for error in errors:
                st.markdown(f'<div class="error-box">⚠️ {error}</div>', unsafe_allow_html=True)
        else:
            data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                email, ameyo_id, str(doj), category,
                associate_manager, employee_type, team_manager, approval_status
            ]
            if append_to_sheet('new_joinee', data):
                st.markdown('<div class="success-box">✅ New Joinee Form Submitted Successfully!</div>', unsafe_allow_html=True)
                st.balloons()
            else:
                st.warning("⚠️ Could not save to Google Sheets. Please check credentials. Form data captured locally.")
                st.session_state['last_submission'] = data

def render_team_shifting_form():
    """Render Team Shifting Form"""
    st.markdown('<div class="form-header">🔄 Team Shifting Form</div>', unsafe_allow_html=True)
    
    # Get categories from sheet
    categories = get_categories()
    
    col1, col2 = st.columns(2)
    
    with col1:
        ameyo_id = st.text_input("🆔 Employee Calling ID (Ameyo) *", placeholder="Enter Ameyo ID", key="ts_ameyo")
        prev_category = st.selectbox("📂 Previous Category *", categories, key="ts_prev_cat")
        curr_category = st.selectbox("📂 Current Category (New) *", categories, key="ts_curr_cat")
        prev_assoc_manager = st.text_input("👨‍💼 Previous Associate Manager ID *", key="ts_prev_mgr")
        curr_assoc_manager = st.text_input("👨‍💼 Current Associate Manager ID *", key="ts_curr_mgr")
        prev_manager = st.text_input("👔 Previous Manager *", key="ts_prev_team_mgr")
    
    with col2:
        curr_manager = st.text_input("👔 Current Manager *", key="ts_curr_team_mgr")
        prev_emp_type = st.selectbox("💼 Previous Employee Type *", EMPLOYEE_TYPES, key="ts_prev_emp")
        movement_date = st.date_input("📅 Movement Date *", key="ts_movement")
        training_start = st.date_input("📅 Training Start Date", key="ts_train_start")
        training_end = st.date_input("📅 Training End Date", key="ts_train_end")
        approval_status = st.selectbox("✅ Approval Status", APPROVAL_OPTIONS, key="ts_approval",
                                       help="Default: Pending - Manager will approve later")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("✅ Submit Team Shifting Form", key="submit_ts"):
        errors = []
        if not validate_ameyo_id(ameyo_id):
            errors.append("Ameyo ID must be numeric and at least 4 digits")
        if prev_category == "Select Category":
            errors.append("Please select previous category")
        if curr_category == "Select Category":
            errors.append("Please select current category")
        if not validate_required(prev_assoc_manager):
            errors.append("Previous Associate Manager ID is required")
        if not validate_required(curr_assoc_manager):
            errors.append("Current Associate Manager ID is required")
        
        if errors:
            for error in errors:
                st.markdown(f'<div class="error-box">⚠️ {error}</div>', unsafe_allow_html=True)
        else:
            data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ameyo_id, prev_category, curr_category, prev_assoc_manager,
                curr_assoc_manager, prev_manager, curr_manager, prev_emp_type,
                str(movement_date), str(training_start), str(training_end), approval_status
            ]
            if append_to_sheet('team_shifting', data):
                st.markdown('<div class="success-box">✅ Team Shifting Form Submitted Successfully!</div>', unsafe_allow_html=True)
                st.balloons()
            else:
                st.warning("⚠️ Could not save to Google Sheets. Please check credentials.")

def render_team_leave_form():
    """Render Team Leave Form"""
    st.markdown('<div class="form-header">🏖️ Team Leave Form</div>', unsafe_allow_html=True)
    
    # Get categories from sheet
    categories = get_categories()
    
    col1, col2 = st.columns(2)
    
    with col1:
        ameyo_id = st.text_input("🆔 Employee Calling ID (Ameyo) *", placeholder="Enter Ameyo ID", key="tl_ameyo")
        curr_category = st.selectbox("📂 Current Category *", categories, key="tl_cat")
        curr_assoc_manager = st.text_input("👨‍💼 Current Associate Manager ID *", key="tl_mgr")
        curr_manager = st.text_input("👔 Current Manager *", key="tl_team_mgr")
    
    with col2:
        leave_type = st.selectbox("📋 Leave Type *", LEAVE_TYPES, key="tl_leave_type")
        leave_start = st.date_input("📅 Leave Start Date *", key="tl_start")
        expected_return = st.date_input("📅 Expected Return Date", key="tl_return")
        approval_status = st.selectbox("✅ Approval Status", APPROVAL_OPTIONS, key="tl_approval",
                                       help="Default: Pending - Manager will approve later")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("✅ Submit Team Leave Form", key="submit_tl"):
        errors = []
        if not validate_ameyo_id(ameyo_id):
            errors.append("Ameyo ID must be numeric and at least 4 digits")
        if curr_category == "Select Category":
            errors.append("Please select current category")
        if not validate_required(curr_assoc_manager):
            errors.append("Current Associate Manager ID is required")
        if leave_type == "Select Leave Type":
            errors.append("Please select leave type")
        
        if errors:
            for error in errors:
                st.markdown(f'<div class="error-box">⚠️ {error}</div>', unsafe_allow_html=True)
        else:
            data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ameyo_id, curr_category, curr_assoc_manager, curr_manager,
                leave_type, str(leave_start), str(expected_return), approval_status
            ]
            if append_to_sheet('team_leave', data):
                st.markdown('<div class="success-box">✅ Team Leave Form Submitted Successfully!</div>', unsafe_allow_html=True)
                st.balloons()
            else:
                st.warning("⚠️ Could not save to Google Sheets. Please check credentials.")

def render_team_rejoining_form():
    """Render Team Rejoining Form"""
    st.markdown('<div class="form-header">🔙 Team Rejoining Form</div>', unsafe_allow_html=True)
    
    # Get categories from sheet
    categories = get_categories()
    
    col1, col2 = st.columns(2)
    
    with col1:
        ameyo_id = st.text_input("🆔 Employee Calling ID (Ameyo) *", placeholder="Enter Ameyo ID", key="tr_ameyo")
        prev_category = st.selectbox("📂 Previous Category *", categories, key="tr_prev_cat")
        curr_category = st.selectbox("📂 Current Category (New) *", categories, key="tr_curr_cat")
        prev_assoc_manager = st.text_input("👨‍💼 Previous Associate Manager ID *", key="tr_prev_mgr")
        curr_assoc_manager = st.text_input("👨‍💼 Current Associate Manager ID *", key="tr_curr_mgr")
    
    with col2:
        prev_manager = st.text_input("👔 Previous Manager *", key="tr_prev_team_mgr")
        curr_manager = st.text_input("👔 Current Manager *", key="tr_curr_team_mgr")
        prev_emp_type = st.selectbox("💼 Previous Employee Type *", EMPLOYEE_TYPES, key="tr_prev_emp")
        rejoining_date = st.date_input("📅 Rejoining Date *", key="tr_rejoin")
        approval_status = st.selectbox("✅ Approval Status", APPROVAL_OPTIONS, key="tr_approval",
                                       help="Default: Pending - Manager will approve later")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("✅ Submit Team Rejoining Form", key="submit_tr"):
        errors = []
        if not validate_ameyo_id(ameyo_id):
            errors.append("Ameyo ID must be numeric and at least 4 digits")
        if prev_category == "Select Category":
            errors.append("Please select previous category")
        if curr_category == "Select Category":
            errors.append("Please select current category")
        
        if errors:
            for error in errors:
                st.markdown(f'<div class="error-box">⚠️ {error}</div>', unsafe_allow_html=True)
        else:
            data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ameyo_id, prev_category, curr_category, prev_assoc_manager,
                curr_assoc_manager, prev_manager, curr_manager, prev_emp_type,
                str(rejoining_date), approval_status
            ]
            if append_to_sheet('team_rejoining', data):
                st.markdown('<div class="success-box">✅ Team Rejoining Form Submitted Successfully!</div>', unsafe_allow_html=True)
                st.balloons()
            else:
                st.warning("⚠️ Could not save to Google Sheets. Please check credentials.")

def render_team_resign_form():
    """Render Team Resign Form"""
    st.markdown('<div class="form-header">📤 Team Resign Form</div>', unsafe_allow_html=True)
    
    # Get categories from sheet
    categories = get_categories()
    
    col1, col2 = st.columns(2)
    
    with col1:
        ameyo_id = st.text_input("🆔 Employee Calling ID (Ameyo) *", placeholder="Enter Ameyo ID", key="tres_ameyo")
        assoc_manager = st.text_input("👨‍💼 Associate Manager ID *", key="tres_mgr")
        category = st.selectbox("📂 Category *", categories, key="tres_cat")
        emp_type = st.selectbox("💼 Employee Type *", EMPLOYEE_TYPES, key="tres_emp")
        team_manager = st.text_input("👔 Team's Manager *", key="tres_team_mgr")
        deactivation_type = st.selectbox("🚫 Deactivation Type *", DEACTIVATION_TYPES, key="tres_deact")
    
    with col2:
        resignation_date = st.date_input("📅 Resignation Date *", help="Date on which you received Resignation Mail", key="tres_resign")
        lwd = st.date_input("📅 LWD (Last Working Day) *", help="To be mentioned when employee would be considered Inactive", key="tres_lwd")
        notice_period = st.number_input("⏰ Notice Period Tenure (days) *", min_value=0, max_value=365, value=30, 
                                        help="Enter notice period in days", key="tres_notice")
        email_approval = st.selectbox("📧 Approval *", APPROVAL_OPTIONS, key="tres_approval")
        training_period = st.number_input("📚 Training Period (days)", min_value=0, max_value=365, value=0, 
                                         help="In case of internal transfer", key="tres_training")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("✅ Submit Team Resign Form", key="submit_tres"):
        errors = []
        if not validate_ameyo_id(ameyo_id):
            errors.append("Ameyo ID must be numeric and at least 4 digits")
        if category == "Select Category":
            errors.append("Please select category")
        if emp_type == "Select Employee Type":
            errors.append("Please select employee type")
        if deactivation_type == "Select Deactivation Type":
            errors.append("Please select deactivation type")
        if email_approval == "Select":
            errors.append("Please select approval status")
        
        if errors:
            for error in errors:
                st.markdown(f'<div class="error-box">⚠️ {error}</div>', unsafe_allow_html=True)
        else:
            data = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ameyo_id, assoc_manager, category, emp_type, team_manager,
                deactivation_type, str(resignation_date), str(lwd),
                notice_period, email_approval, training_period
            ]
            if append_to_sheet('team_resign', data):
                st.markdown('<div class="success-box">✅ Team Resign Form Submitted Successfully!</div>', unsafe_allow_html=True)
                st.balloons()
            else:
                st.warning("⚠️ Could not save to Google Sheets. Please check credentials.")

def render_analytics_dashboard():
    """Render Analytics Dashboard"""
    st.markdown('<div class="form-header">📊 Team Analytics Dashboard</div>', unsafe_allow_html=True)
    
    # Check Google Sheets connection
    client = get_google_sheets_client()
    
    if client:
        try:
            df_joinee = get_all_data('new_joinee')
            df_shifting = get_all_data('team_shifting')
            df_leave = get_all_data('team_leave')
            df_rejoining = get_all_data('team_rejoining')
            df_resign = get_all_data('team_resign')
            
            # Summary Metrics
            st.markdown("### 📈 Summary Metrics")
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric("👤 New Joinees", len(df_joinee) if not df_joinee.empty else 0)
            with col2:
                st.metric("🔄 Team Shifts", len(df_shifting) if not df_shifting.empty else 0)
            with col3:
                st.metric("🏖️ On Leave", len(df_leave) if not df_leave.empty else 0)
            with col4:
                st.metric("🔙 Rejoined", len(df_rejoining) if not df_rejoining.empty else 0)
            with col5:
                st.metric("📤 Resignations", len(df_resign) if not df_resign.empty else 0)
            
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            
            # Charts Section
            tab1, tab2, tab3, tab4 = st.tabs(["📊 Category Distribution", "📈 Trends", "👥 Manager Analysis", "📋 Data Tables"])
            
            with tab1:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("#### New Joinees by Category")
                    if not df_joinee.empty and 'Category' in df_joinee.columns:
                        fig = px.pie(df_joinee, names='Category', 
                                    color_discrete_sequence=px.colors.qualitative.Set3)
                        fig.update_traces(textposition='inside', textinfo='percent+label')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No data available yet")
                
                with col2:
                    st.markdown("#### Resignations by Category")
                    if not df_resign.empty and 'Category' in df_resign.columns:
                        fig = px.pie(df_resign, names='Category',
                                    color_discrete_sequence=px.colors.qualitative.Pastel)
                        fig.update_traces(textposition='inside', textinfo='percent+label')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No data available yet")
            
            with tab2:
                st.markdown("#### Team Movement Trends")
                
                # Aggregate data by month if available
                all_data = []
                for df, label in [(df_joinee, 'New Joinees'), (df_resign, 'Resignations'), 
                                  (df_shifting, 'Team Shifts')]:
                    if not df.empty and 'Timestamp' in df.columns:
                        df['Month'] = pd.to_datetime(df['Timestamp']).dt.to_period('M').astype(str)
                        monthly = df.groupby('Month').size().reset_index(name='Count')
                        monthly['Type'] = label
                        all_data.append(monthly)
                
                if all_data:
                    combined = pd.concat(all_data)
                    fig = px.line(combined, x='Month', y='Count', color='Type',
                                 markers=True, color_discrete_sequence=['#667eea', '#f45c43', '#11998e'])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No trend data available yet")
            
            with tab3:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("#### Team Distribution by Manager")
                    if not df_joinee.empty and "Team's Manager" in df_joinee.columns:
                        manager_counts = df_joinee["Team's Manager"].value_counts().head(10)
                        fig = px.bar(x=manager_counts.index, y=manager_counts.values,
                                    labels={'x': 'Manager', 'y': 'Team Size'},
                                    color=manager_counts.values,
                                    color_continuous_scale='Viridis')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No data available yet")
                
                with col2:
                    st.markdown("#### Deactivation Types")
                    if not df_resign.empty and 'Deactivation Type' in df_resign.columns:
                        deact_counts = df_resign['Deactivation Type'].value_counts()
                        fig = px.bar(x=deact_counts.index, y=deact_counts.values,
                                    labels={'x': 'Deactivation Type', 'y': 'Count'},
                                    color=deact_counts.values,
                                    color_continuous_scale='Reds')
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No data available yet")
            
            with tab4:
                st.markdown("#### 📋 Data Tables")
                
                data_option = st.selectbox("Select Data to View", 
                                          ["New Joinees", "Team Shifting", "Team Leave", "Team Rejoining", "Team Resign"])
                
                data_map = {
                    "New Joinees": df_joinee,
                    "Team Shifting": df_shifting,
                    "Team Leave": df_leave,
                    "Team Rejoining": df_rejoining,
                    "Team Resign": df_resign
                }
                
                selected_df = data_map[data_option]
                if not selected_df.empty:
                    st.dataframe(selected_df, use_container_width=True)
                    
                    # Download button
                    csv = selected_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download as CSV",
                        data=csv,
                        file_name=f"{data_option.lower().replace(' ', '_')}_data.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("No data available for this selection")
        
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            render_demo_analytics()
    else:
        st.warning("⚠️ Google Sheets not connected. Showing demo analytics.")
        render_demo_analytics()

def render_demo_analytics():
    """Render demo analytics when Google Sheets is not connected"""
    # Demo metrics
    st.markdown("### 📈 Demo Summary Metrics")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("👤 New Joinees", 25, delta="+5")
    with col2:
        st.metric("🔄 Team Shifts", 12, delta="+3")
    with col3:
        st.metric("🏖️ On Leave", 8, delta="-2")
    with col4:
        st.metric("🔙 Rejoined", 5, delta="+2")
    with col5:
        st.metric("📤 Resignations", 3, delta="-1")
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    # Demo charts
    tab1, tab2 = st.tabs(["📊 Category Distribution", "📈 Trends"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### New Joinees by Category (Demo)")
            demo_data = pd.DataFrame({
                'Category': ['JEE', 'NEET', 'Foundation', 'GATE', 'UPSC'],
                'Count': [8, 6, 5, 3, 3]
            })
            fig = px.pie(demo_data, names='Category', values='Count',
                        color_discrete_sequence=px.colors.qualitative.Set3)
            fig.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("#### Employee Types (Demo)")
            demo_data2 = pd.DataFrame({
                'Type': ['Full Time', 'Contract', 'Part Time', 'Trainee'],
                'Count': [15, 5, 3, 2]
            })
            fig = px.pie(demo_data2, names='Type', values='Count',
                        color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("#### Team Movement Trends (Demo)")
        months = ['Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan']
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=months, y=[5, 8, 6, 10, 7, 9], mode='lines+markers', 
                                name='New Joinees', line=dict(color='#667eea', width=3)))
        fig.add_trace(go.Scatter(x=months, y=[2, 3, 4, 3, 5, 4], mode='lines+markers', 
                                name='Resignations', line=dict(color='#f45c43', width=3)))
        fig.add_trace(go.Scatter(x=months, y=[1, 2, 1, 2, 3, 2], mode='lines+markers', 
                                name='Team Shifts', line=dict(color='#11998e', width=3)))
        
        fig.update_layout(
            xaxis_title='Month',
            yaxis_title='Count',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
            template='plotly_white'
        )
        st.plotly_chart(fig, use_container_width=True)

# ========================== APPROVAL MANAGEMENT ==========================

def update_approval_status(sheet_key, row_index, new_status):
    """Update approval status for a specific row in a sheet"""
    try:
        client = get_google_sheets_client()
        if client:
            spreadsheet = get_or_create_spreadsheet(client)
            sheet = spreadsheet.worksheet(SHEETS[sheet_key])
            
            # Find the Approval Status column
            headers = sheet.row_values(1)
            approval_col = None
            for i, header in enumerate(headers):
                if 'Approval' in header:
                    approval_col = i + 1  # 1-indexed
                    break
            
            if approval_col:
                # row_index is 0-indexed from dataframe, add 2 for header and 1-indexing
                sheet.update_cell(row_index + 2, approval_col, new_status)
                return True
    except Exception as e:
        st.error(f"Error updating approval: {str(e)}")
        return False
    return False

def render_approval_management():
    """Render Approval Management Page"""
    st.markdown('<div class="form-header">✅ Approval Management</div>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="form-card">
        <p>📋 <strong>Manager Approval Dashboard</strong> - Review and approve pending entries from all forms.</p>
        <p>🔍 View entry details and update approval status for each submission.</p>
    </div>
    """, unsafe_allow_html=True)
    
    client = get_google_sheets_client()
    
    if not client:
        st.warning("⚠️ Please connect to Google Sheets to manage approvals.")
        return
    
    # Form selection
    form_options = {
        "👤 New Joinee": 'new_joinee',
        "🔄 Team Shifting": 'team_shifting',
        "🏖️ Team Leave": 'team_leave',
        "🔙 Team Rejoining": 'team_rejoining',
        "📤 Team Resign": 'team_resign'
    }
    
    # Filter options
    col1, col2 = st.columns(2)
    with col1:
        selected_form = st.selectbox("📂 Select Form Type", list(form_options.keys()))
    with col2:
        status_filter = st.selectbox("🔍 Filter by Status", ["All", "Pending", "Yes", "No"])
    
    sheet_key = form_options[selected_form]
    
    # Get data
    df = get_all_data(sheet_key)
    
    if df.empty:
        st.info(f"📭 No entries found for {selected_form}")
        return
    
    # Find approval column
    approval_col = None
    for col in df.columns:
        if 'Approval' in col:
            approval_col = col
            break
    
    if not approval_col:
        st.warning("⚠️ No Approval Status column found in this form's data.")
        st.dataframe(df, use_container_width=True)
        return
    
    # Filter data based on status
    if status_filter != "All":
        filtered_df = df[df[approval_col] == status_filter]
    else:
        filtered_df = df
    
    # Summary metrics
    st.markdown("### 📈 Approval Summary")
    col1, col2, col3, col4 = st.columns(4)
    
    total_entries = len(df)
    pending_count = len(df[df[approval_col] == 'Pending']) if approval_col in df.columns else 0
    approved_count = len(df[df[approval_col] == 'Yes']) if approval_col in df.columns else 0
    rejected_count = len(df[df[approval_col] == 'No']) if approval_col in df.columns else 0
    
    with col1:
        st.metric("📊 Total Entries", total_entries)
    with col2:
        st.metric("⏳ Pending", pending_count, delta=f"{pending_count} awaiting")
    with col3:
        st.metric("✅ Approved", approved_count)
    with col4:
        st.metric("❌ Rejected", rejected_count)
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    # Display entries for approval
    if filtered_df.empty:
        st.info(f"📭 No {status_filter.lower()} entries found.")
        return
    
    st.markdown(f"### 📋 {selected_form} Entries ({len(filtered_df)} records)")
    
    # Create tabs for list view and detailed view
    tab1, tab2 = st.tabs(["📑 List View", "🔍 Detailed Review"])
    
    with tab1:
        # Show data table with status colors
        st.dataframe(filtered_df, use_container_width=True, height=400)
        
        # Download button
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Filtered Data",
            data=csv,
            file_name=f"{sheet_key}_filtered_data.csv",
            mime="text/csv"
        )
    
    with tab2:
        st.markdown("#### 🔍 Review & Approve Individual Entries")
        
        # Add row number to display
        filtered_df_display = filtered_df.reset_index()
        filtered_df_display['Row #'] = filtered_df_display.index + 1
        
        # Select entry to review
        if 'Employee Calling ID (Ameyo)' in filtered_df.columns:
            id_col = 'Employee Calling ID (Ameyo)'
        elif 'Employee Email ID' in filtered_df.columns:
            id_col = 'Employee Email ID'
        else:
            id_col = filtered_df.columns[1] if len(filtered_df.columns) > 1 else filtered_df.columns[0]
        
        # Create selection options with index
        selection_options = [f"Row {i+1}: {row[id_col]} ({row.get('Timestamp', 'N/A')})" 
                           for i, row in filtered_df.iterrows()]
        
        if selection_options:
            selected_entry = st.selectbox("Select Entry to Review", selection_options)
            
            # Get selected row index
            selected_idx = selection_options.index(selected_entry)
            original_idx = filtered_df.index[selected_idx]
            selected_row = df.loc[original_idx]
            
            # Display entry details in a nice card format
            st.markdown("---")
            st.markdown("#### 📄 Entry Details")
            
            col1, col2 = st.columns(2)
            
            # Display fields in two columns
            fields = list(selected_row.items())
            mid = len(fields) // 2
            
            with col1:
                for key, value in fields[:mid]:
                    if 'Approval' in key:
                        status_color = "🟡" if value == "Pending" else ("🟢" if value == "Yes" else "🔴")
                        st.markdown(f"**{key}:** {status_color} {value}")
                    else:
                        st.markdown(f"**{key}:** {value}")
            
            with col2:
                for key, value in fields[mid:]:
                    if 'Approval' in key:
                        status_color = "🟡" if value == "Pending" else ("🟢" if value == "Yes" else "🔴")
                        st.markdown(f"**{key}:** {status_color} {value}")
                    else:
                        st.markdown(f"**{key}:** {value}")
            
            # Approval action buttons
            st.markdown("---")
            st.markdown("#### ⚡ Take Action")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("✅ Approve", key=f"approve_{original_idx}", type="primary"):
                    if update_approval_status(sheet_key, original_idx, "Yes"):
                        st.success("✅ Entry Approved Successfully!")
                        st.cache_data.clear()
                        st.rerun()
            
            with col2:
                if st.button("❌ Reject", key=f"reject_{original_idx}"):
                    if update_approval_status(sheet_key, original_idx, "No"):
                        st.warning("❌ Entry Rejected")
                        st.cache_data.clear()
                        st.rerun()
            
            with col3:
                if st.button("⏳ Set Pending", key=f"pending_{original_idx}"):
                    if update_approval_status(sheet_key, original_idx, "Pending"):
                        st.info("⏳ Entry set to Pending")
                        st.cache_data.clear()
                        st.rerun()
    
    # Bulk approval section
    st.markdown("---")
    st.markdown("### ⚡ Bulk Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("✅ Approve All Pending", key="bulk_approve"):
            pending_entries = df[df[approval_col] == 'Pending']
            if not pending_entries.empty:
                success_count = 0
                for idx in pending_entries.index:
                    if update_approval_status(sheet_key, idx, "Yes"):
                        success_count += 1
                st.success(f"✅ Approved {success_count} entries!")
                st.cache_data.clear()
                st.rerun()
            else:
                st.info("No pending entries to approve")
    
    with col2:
        if st.button("❌ Reject All Pending", key="bulk_reject"):
            pending_entries = df[df[approval_col] == 'Pending']
            if not pending_entries.empty:
                success_count = 0
                for idx in pending_entries.index:
                    if update_approval_status(sheet_key, idx, "No"):
                        success_count += 1
                st.warning(f"❌ Rejected {success_count} entries!")
                st.cache_data.clear()
                st.rerun()
            else:
                st.info("No pending entries to reject")
    
    with col3:
        if st.button("🔄 Refresh Data", key="refresh"):
            st.cache_data.clear()
            st.rerun()

# ========================== COMBINED FORMS PAGE ==========================

def render_forms_page():
    """Render combined forms page with form selector"""
    st.markdown('<div class="form-header">📝 Team Forms</div>', unsafe_allow_html=True)
    
    # Form selector with icons
    form_options = {
        "👤 New Joinee Form": "new_joinee",
        "🔄 Team Shifting Form": "team_shifting",
        "🏖️ Team Leave Form": "team_leave",
        "🔙 Team Rejoining Form": "team_rejoining",
        "📤 Team Resign Form": "team_resign"
    }
    
    # Create a nice selector UI
    st.markdown("""
    <style>
        .form-selector-container {
            background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
            padding: 1.5rem;
            border-radius: 15px;
            margin-bottom: 2rem;
            border-left: 5px solid #667eea;
        }
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        selected_form = st.selectbox(
            "📋 Select Form Type",
            list(form_options.keys()),
            key="form_selector",
            help="Choose which form you want to fill"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        # Show form description
        form_descriptions = {
            "👤 New Joinee Form": "Register new team members",
            "🔄 Team Shifting Form": "Internal team movements",
            "🏖️ Team Leave Form": "Extended leave tracking",
            "🔙 Team Rejoining Form": "Return from leave",
            "📤 Team Resign Form": "Resignation handling"
        }
        st.caption(f"ℹ️ {form_descriptions[selected_form]}")
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    # Render the selected form
    if selected_form == "👤 New Joinee Form":
        render_new_joinee_form()
    elif selected_form == "🔄 Team Shifting Form":
        render_team_shifting_form()
    elif selected_form == "🏖️ Team Leave Form":
        render_team_leave_form()
    elif selected_form == "🔙 Team Rejoining Form":
        render_team_rejoining_form()
    elif selected_form == "📤 Team Resign Form":
        render_team_resign_form()

# ========================== MAIN APPLICATION ==========================

def main():
    render_header()
    
    # Sidebar Navigation
    with st.sidebar:
        st.markdown("""
        <div style="text-align: center; padding: 1rem;">
            <h2 style="color: #667eea;">📋 Navigation</h2>
        </div>
        """, unsafe_allow_html=True)
        
        menu_options = [
            "🏠 Home",
            "� Team Forms",
            "✅ Approval Management",
            "📊 Team Analytics"
        ]
        
        selected = st.radio("Select Option", menu_options, label_visibility="collapsed")
        
        st.markdown("---")
        
        # Connection Status
        client = get_google_sheets_client()
        if client:
            st.success("✅ Google Sheets Connected")
        else:
            st.warning("⚠️ Google Sheets Not Connected")
            st.caption("Add credentials.json to connect")
        
        st.markdown("---")
        st.markdown("""
        <div style="text-align: center; font-size: 0.8rem; color: #666;">
            <p>© 2025 Counselling Team</p>
            <p>Management System v1.0</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Main Content
    if selected == "🏠 Home":
        st.markdown("""
        <div class="form-card">
            <h2>👋 Welcome to Counselling Team Management System</h2>
            <p>This system helps manage all team movements, joinings, and transitions efficiently.</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 📋 System Features")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.info("""
            **📝 Team Forms**
            
            All team management forms in one place:
            - 👤 New Joinee Form
            - 🔄 Team Shifting Form
            - 🏖️ Team Leave Form
            - 🔙 Team Rejoining Form
            - 📤 Team Resign Form
            """)
            
            st.info("""
            **📊 Team Analytics**
            
            View comprehensive team insights, trends, and downloadable reports.
            """)
        
        with col2:
            st.info("""
            **✅ Approval Management**
            
            Manager dashboard to:
            - Review pending entries
            - View entry details
            - Approve or reject submissions
            - Bulk approval actions
            """)
        
        st.markdown("---")
        st.markdown("### 🚀 Quick Start Guide")
        st.markdown("""
        1. **Go to Team Forms** → Select the form type you need
        2. **Fill in all required fields** (marked with *)
        3. **Click Submit** → Data saved with Pending status
        4. **Approval Management** → Managers review and approve entries
        5. **Team Analytics** → View insights and reports
        """)
    
    elif selected == "📝 Team Forms":
        render_forms_page()
    
    elif selected == "✅ Approval Management":
        render_approval_management()
    
    elif selected == "📊 Team Analytics":
        render_analytics_dashboard()

if __name__ == "__main__":
    main()
