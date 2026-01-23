"""
Counselling Team Management Module
===================================
Pure Python module for managing counselling team forms with Google Sheets integration.
Compatible with Apache Airflow.

Forms:
1. New Joinee Form
2. Team Shifting Form
3. Team Leave Form
4. Team Rejoining Form
5. Team Resign Form
"""

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime, date
import re
import json
import sys
import io
from typing import Dict, List, Optional, Tuple, Any

# Fix encoding for Windows console
if sys.platform == 'win32':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except:
        pass

# ========================== CONFIGURATION ==========================

SPREADSHEET_NAME = "Counselling Mapping Data"
CREDENTIALS_FILE = r'C:\PW Workspace\abhijeet-ba-b12d60a61d7f.json'
SCOPES = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']

# Sheet names for each form
SHEETS = {
    'new_joinee': 'New Joinee Responses',
    'team_shifting': 'Team Shifting Responses',
    'team_leave': 'Team Leave Responses',
    'team_rejoining': 'Team Rejoining Responses',
    'team_resign': 'Team Resign Responses',
    'category_dropdown': 'Category Dropdown'
}

# Headers for each sheet
HEADERS = {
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

# Valid options for dropdowns
EMPLOYEE_TYPES = ['Inhouse', 'BPO', 'GIG']
DEACTIVATION_TYPES = ['Resigned', 'Terminated']
LEAVE_TYPES = ['Maternity Leave', 'Medical Leave', 'Personal Leave', 'Study Leave', 'Other']
APPROVAL_STATUS = ['Pending', 'Yes', 'No']


# ========================== GOOGLE SHEETS CLIENT ==========================

class GoogleSheetsClient:
    """Google Sheets client for managing spreadsheet operations."""
    
    def __init__(self, credentials_file: str = CREDENTIALS_FILE):
        self.credentials_file = credentials_file
        self.client = None
        self.spreadsheet = None
        
    def connect(self) -> bool:
        """Connect to Google Sheets."""
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_file, SCOPES
            )
            self.client = gspread.authorize(creds)
            print("[OK] Connected to Google Sheets successfully!")
            return True
        except Exception as e:
            print(f"[ERROR] Error connecting to Google Sheets: {str(e)}")
            return False
    
    def get_or_create_spreadsheet(self) -> gspread.Spreadsheet:
        """Get or create the main spreadsheet."""
        if not self.client:
            self.connect()
        
        try:
            self.spreadsheet = self.client.open(SPREADSHEET_NAME)
            print(f"[SHEET] Opened spreadsheet: {SPREADSHEET_NAME}")
        except gspread.SpreadsheetNotFound:
            self.spreadsheet = self.client.create(SPREADSHEET_NAME)
            print(f"[SHEET] Created new spreadsheet: {SPREADSHEET_NAME}")
        
        return self.spreadsheet
    
    def get_or_create_sheet(self, sheet_key: str) -> gspread.Worksheet:
        """Get or create a specific sheet with headers."""
        if not self.spreadsheet:
            self.get_or_create_spreadsheet()
        
        sheet_name = SHEETS.get(sheet_key)
        headers = HEADERS.get(sheet_key, [])
        
        try:
            sheet = self.spreadsheet.worksheet(sheet_name)
        except gspread.WorksheetNotFound:
            sheet = self.spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=20)
            if headers:
                sheet.append_row(headers)
            print(f"[SHEET] Created new sheet: {sheet_name}")
        
        return sheet
    
    def append_row(self, sheet_key: str, data: List) -> Tuple[bool, str]:
        """Append a row to a specific sheet."""
        try:
            sheet = self.get_or_create_sheet(sheet_key)
            sheet.append_row(data)
            return True, f"[OK] Data appended to {SHEETS[sheet_key]} successfully!"
        except Exception as e:
            return False, f"[ERROR] Error appending data: {str(e)}"
    
    def get_all_data(self, sheet_key: str) -> List[Dict]:
        """Get all data from a specific sheet."""
        try:
            sheet = self.get_or_create_sheet(sheet_key)
            return sheet.get_all_records()
        except Exception as e:
            print(f"[ERROR] Error getting data: {str(e)}")
            return []
    
    def get_categories(self) -> List[str]:
        """Get categories from the Category Dropdown sheet."""
        try:
            sheet = self.get_or_create_sheet('category_dropdown')
            categories = sheet.col_values(1)
            # Filter out empty values
            categories = [cat.strip() for cat in categories if cat and cat.strip()]
            return categories if categories else ['Default Category']
        except Exception as e:
            print(f"[ERROR] Error getting categories: {str(e)}")
            return ['Default Category']
    
    def update_approval_status(self, sheet_key: str, row_index: int, new_status: str) -> Tuple[bool, str]:
        """Update approval status for a specific row."""
        try:
            sheet = self.get_or_create_sheet(sheet_key)
            headers = sheet.row_values(1)
            
            # Find approval column
            approval_col = None
            for i, header in enumerate(headers):
                if 'Approval' in header:
                    approval_col = i + 1
                    break
            
            if approval_col:
                sheet.update_cell(row_index + 1, approval_col, new_status)  # +1 for header
                return True, f"[OK] Approval status updated to '{new_status}'"
            else:
                return False, "[ERROR] Approval column not found"
        except Exception as e:
            return False, f"[ERROR] Error updating approval: {str(e)}"


# ========================== VALIDATORS ==========================

class Validators:
    """Validation functions for form fields."""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """Validate email format."""
        if not email:
            return False, "Email is required"
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(pattern, email):
            return True, "Valid email"
        return False, "Invalid email format"
    
    @staticmethod
    def validate_ameyo_id(ameyo_id: str) -> Tuple[bool, str]:
        """Validate Ameyo ID (numeric, min 4 digits)."""
        if not ameyo_id:
            return False, "Ameyo ID is required"
        if not ameyo_id.isdigit():
            return False, "Ameyo ID must be numeric"
        if len(ameyo_id) < 4:
            return False, "Ameyo ID must be at least 4 digits"
        return True, "Valid Ameyo ID"
    
    @staticmethod
    def validate_required(value: Any, field_name: str = "Field") -> Tuple[bool, str]:
        """Check if field is not empty."""
        if value and str(value).strip():
            return True, f"Valid {field_name}"
        return False, f"{field_name} is required"
    
    @staticmethod
    def validate_employee_type(emp_type: str) -> Tuple[bool, str]:
        """Validate employee type."""
        if emp_type in EMPLOYEE_TYPES:
            return True, "Valid employee type"
        return False, f"Employee type must be one of: {', '.join(EMPLOYEE_TYPES)}"
    
    @staticmethod
    def validate_deactivation_type(deact_type: str) -> Tuple[bool, str]:
        """Validate deactivation type."""
        if deact_type in DEACTIVATION_TYPES:
            return True, "Valid deactivation type"
        return False, f"Deactivation type must be one of: {', '.join(DEACTIVATION_TYPES)}"
    
    @staticmethod
    def validate_leave_type(leave_type: str) -> Tuple[bool, str]:
        """Validate leave type."""
        if leave_type in LEAVE_TYPES:
            return True, "Valid leave type"
        return False, f"Leave type must be one of: {', '.join(LEAVE_TYPES)}"
    
    @staticmethod
    def validate_approval_status(status: str) -> Tuple[bool, str]:
        """Validate approval status."""
        if status in APPROVAL_STATUS:
            return True, "Valid approval status"
        return False, f"Approval status must be one of: {', '.join(APPROVAL_STATUS)}"
    
    @staticmethod
    def validate_date(date_value: Any) -> Tuple[bool, str]:
        """Validate date value."""
        if isinstance(date_value, (date, datetime)):
            return True, "Valid date"
        if isinstance(date_value, str):
            try:
                datetime.strptime(date_value, "%Y-%m-%d")
                return True, "Valid date"
            except ValueError:
                pass
        return False, "Invalid date format (use YYYY-MM-DD)"
    
    @staticmethod
    def validate_numeric(value: Any, field_name: str = "Field", min_val: int = 0, max_val: int = 365) -> Tuple[bool, str]:
        """Validate numeric value within range."""
        try:
            num = int(value)
            if min_val <= num <= max_val:
                return True, f"Valid {field_name}"
            return False, f"{field_name} must be between {min_val} and {max_val}"
        except (ValueError, TypeError):
            return False, f"{field_name} must be a number"


# ========================== FORM HANDLERS ==========================

class FormHandler:
    """Handles form submissions and validations."""
    
    def __init__(self, gs_client: GoogleSheetsClient = None):
        self.gs_client = gs_client or GoogleSheetsClient()
        self.validators = Validators()
    
    def _format_date(self, date_value: Any) -> str:
        """Format date to string."""
        if isinstance(date_value, (date, datetime)):
            return date_value.strftime("%Y-%m-%d")
        return str(date_value) if date_value else ""
    
    def submit_new_joinee(self, 
                          email: str,
                          ameyo_id: str,
                          doj: Any,
                          category: str,
                          associate_manager_id: str,
                          employee_type: str,
                          team_manager: str,
                          approval_status: str = "Pending") -> Dict:
        """
        Submit New Joinee Form.
        
        Args:
            email: Employee email ID
            ameyo_id: Employee Calling ID (Ameyo)
            doj: Date of Joining
            category: Category to be aligned
            associate_manager_id: Associate Manager ID
            employee_type: Employee Type (Inhouse/BPO/GIG)
            team_manager: Team's Manager
            approval_status: Approval Status (Pending/Yes/No)
        
        Returns:
            Dict with success status, message, and any errors
        """
        errors = []
        
        # Validations
        valid, msg = self.validators.validate_email(email)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_ameyo_id(ameyo_id)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(category, "Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(associate_manager_id, "Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_employee_type(employee_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(team_manager, "Team Manager")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_approval_status(approval_status)
        if not valid:
            errors.append(msg)
        
        if errors:
            return {"success": False, "message": "Validation failed", "errors": errors}
        
        # Prepare data
        data = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            email,
            ameyo_id,
            self._format_date(doj),
            category,
            associate_manager_id,
            employee_type,
            team_manager,
            approval_status
        ]
        
        # Submit to Google Sheets
        success, message = self.gs_client.append_row('new_joinee', data)
        
        return {
            "success": success,
            "message": message,
            "data": dict(zip(HEADERS['new_joinee'], data)),
            "errors": []
        }
    
    def submit_team_shifting(self,
                             ameyo_id: str,
                             prev_category: str,
                             curr_category: str,
                             prev_assoc_manager_id: str,
                             curr_assoc_manager_id: str,
                             prev_manager: str,
                             curr_manager: str,
                             prev_employee_type: str,
                             movement_date: Any,
                             training_start_date: Any = None,
                             training_end_date: Any = None,
                             approval_status: str = "Pending") -> Dict:
        """
        Submit Team Shifting Form.
        
        Args:
            ameyo_id: Employee Calling ID (Ameyo)
            prev_category: Previous Category
            curr_category: Current Category (New)
            prev_assoc_manager_id: Previous Associate Manager ID
            curr_assoc_manager_id: Current Associate Manager ID
            prev_manager: Previous Manager
            curr_manager: Current Manager
            prev_employee_type: Previous Employee Type
            movement_date: Movement Date
            training_start_date: Training Start Date (optional)
            training_end_date: Training End Date (optional)
            approval_status: Approval Status (Pending/Yes/No)
        
        Returns:
            Dict with success status, message, and any errors
        """
        errors = []
        
        # Validations
        valid, msg = self.validators.validate_ameyo_id(ameyo_id)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(prev_category, "Previous Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_category, "Current Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(prev_assoc_manager_id, "Previous Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_assoc_manager_id, "Current Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_employee_type(prev_employee_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_approval_status(approval_status)
        if not valid:
            errors.append(msg)
        
        if errors:
            return {"success": False, "message": "Validation failed", "errors": errors}
        
        # Prepare data
        data = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ameyo_id,
            prev_category,
            curr_category,
            prev_assoc_manager_id,
            curr_assoc_manager_id,
            prev_manager,
            curr_manager,
            prev_employee_type,
            self._format_date(movement_date),
            self._format_date(training_start_date),
            self._format_date(training_end_date),
            approval_status
        ]
        
        # Submit to Google Sheets
        success, message = self.gs_client.append_row('team_shifting', data)
        
        return {
            "success": success,
            "message": message,
            "data": dict(zip(HEADERS['team_shifting'], data)),
            "errors": []
        }
    
    def submit_team_leave(self,
                          ameyo_id: str,
                          curr_category: str,
                          curr_assoc_manager_id: str,
                          curr_manager: str,
                          leave_type: str,
                          leave_start_date: Any,
                          expected_return_date: Any = None,
                          approval_status: str = "Pending") -> Dict:
        """
        Submit Team Leave Form.
        
        Args:
            ameyo_id: Employee Calling ID (Ameyo)
            curr_category: Current Category
            curr_assoc_manager_id: Current Associate Manager ID
            curr_manager: Current Manager
            leave_type: Leave Type
            leave_start_date: Leave Start Date
            expected_return_date: Expected Return Date (optional)
            approval_status: Approval Status (Pending/Yes/No)
        
        Returns:
            Dict with success status, message, and any errors
        """
        errors = []
        
        # Validations
        valid, msg = self.validators.validate_ameyo_id(ameyo_id)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_category, "Current Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_assoc_manager_id, "Current Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_leave_type(leave_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_approval_status(approval_status)
        if not valid:
            errors.append(msg)
        
        if errors:
            return {"success": False, "message": "Validation failed", "errors": errors}
        
        # Prepare data
        data = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ameyo_id,
            curr_category,
            curr_assoc_manager_id,
            curr_manager,
            leave_type,
            self._format_date(leave_start_date),
            self._format_date(expected_return_date),
            approval_status
        ]
        
        # Submit to Google Sheets
        success, message = self.gs_client.append_row('team_leave', data)
        
        return {
            "success": success,
            "message": message,
            "data": dict(zip(HEADERS['team_leave'], data)),
            "errors": []
        }
    
    def submit_team_rejoining(self,
                              ameyo_id: str,
                              prev_category: str,
                              curr_category: str,
                              prev_assoc_manager_id: str,
                              curr_assoc_manager_id: str,
                              prev_manager: str,
                              curr_manager: str,
                              prev_employee_type: str,
                              rejoining_date: Any,
                              approval_status: str = "Pending") -> Dict:
        """
        Submit Team Rejoining Form.
        
        Args:
            ameyo_id: Employee Calling ID (Ameyo)
            prev_category: Previous Category
            curr_category: Current Category (New)
            prev_assoc_manager_id: Previous Associate Manager ID
            curr_assoc_manager_id: Current Associate Manager ID
            prev_manager: Previous Manager
            curr_manager: Current Manager
            prev_employee_type: Previous Employee Type
            rejoining_date: Rejoining Date
            approval_status: Approval Status (Pending/Yes/No)
        
        Returns:
            Dict with success status, message, and any errors
        """
        errors = []
        
        # Validations
        valid, msg = self.validators.validate_ameyo_id(ameyo_id)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(prev_category, "Previous Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_category, "Current Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(prev_assoc_manager_id, "Previous Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(curr_assoc_manager_id, "Current Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_employee_type(prev_employee_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_approval_status(approval_status)
        if not valid:
            errors.append(msg)
        
        if errors:
            return {"success": False, "message": "Validation failed", "errors": errors}
        
        # Prepare data
        data = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ameyo_id,
            prev_category,
            curr_category,
            prev_assoc_manager_id,
            curr_assoc_manager_id,
            prev_manager,
            curr_manager,
            prev_employee_type,
            self._format_date(rejoining_date),
            approval_status
        ]
        
        # Submit to Google Sheets
        success, message = self.gs_client.append_row('team_rejoining', data)
        
        return {
            "success": success,
            "message": message,
            "data": dict(zip(HEADERS['team_rejoining'], data)),
            "errors": []
        }
    
    def submit_team_resign(self,
                           ameyo_id: str,
                           associate_manager_id: str,
                           category: str,
                           employee_type: str,
                           team_manager: str,
                           deactivation_type: str,
                           resignation_date: Any,
                           lwd: Any,
                           notice_period_tenure: int,
                           approval_status: str = "Pending",
                           training_period_days: int = 0) -> Dict:
        """
        Submit Team Resign Form.
        
        Args:
            ameyo_id: Employee Calling ID (Ameyo)
            associate_manager_id: Associate Manager ID
            category: Category
            employee_type: Employee Type (Inhouse/BPO/GIG)
            team_manager: Team's Manager
            deactivation_type: Deactivation Type (Resigned/Terminated)
            resignation_date: Resignation Date
            lwd: Last Working Day
            notice_period_tenure: Notice Period in days
            approval_status: Approval Status (Pending/Yes/No)
            training_period_days: Training Period in days (for internal transfer)
        
        Returns:
            Dict with success status, message, and any errors
        """
        errors = []
        
        # Validations
        valid, msg = self.validators.validate_ameyo_id(ameyo_id)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(associate_manager_id, "Associate Manager ID")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(category, "Category")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_employee_type(employee_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_required(team_manager, "Team Manager")
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_deactivation_type(deactivation_type)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_numeric(notice_period_tenure, "Notice Period Tenure", 0, 365)
        if not valid:
            errors.append(msg)
        
        valid, msg = self.validators.validate_approval_status(approval_status)
        if not valid:
            errors.append(msg)
        
        if errors:
            return {"success": False, "message": "Validation failed", "errors": errors}
        
        # Prepare data
        data = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ameyo_id,
            associate_manager_id,
            category,
            employee_type,
            team_manager,
            deactivation_type,
            self._format_date(resignation_date),
            self._format_date(lwd),
            notice_period_tenure,
            approval_status,
            training_period_days
        ]
        
        # Submit to Google Sheets
        success, message = self.gs_client.append_row('team_resign', data)
        
        return {
            "success": success,
            "message": message,
            "data": dict(zip(HEADERS['team_resign'], data)),
            "errors": []
        }


# ========================== APPROVAL MANAGER ==========================

class ApprovalManager:
    """Handles approval workflows for all forms."""
    
    def __init__(self, gs_client: GoogleSheetsClient = None):
        self.gs_client = gs_client or GoogleSheetsClient()
        # Ensure connection if new client was created
        if not self.gs_client.client:
            self.gs_client.connect()
    
    def get_pending_entries(self, sheet_key: str) -> List[Dict]:
        """Get all pending entries for a specific form."""
        all_data = self.gs_client.get_all_data(sheet_key)
        pending = [entry for entry in all_data if entry.get('Approval Status') == 'Pending']
        return pending
    
    def get_all_entries(self, sheet_key: str, status_filter: str = None) -> List[Dict]:
        """Get all entries with optional status filter."""
        all_data = self.gs_client.get_all_data(sheet_key)
        if status_filter:
            all_data = [entry for entry in all_data if entry.get('Approval Status') == status_filter]
        return all_data
    
    def approve_entry(self, sheet_key: str, row_index: int) -> Tuple[bool, str]:
        """Approve a specific entry."""
        return self.gs_client.update_approval_status(sheet_key, row_index, "Yes")
    
    def reject_entry(self, sheet_key: str, row_index: int) -> Tuple[bool, str]:
        """Reject a specific entry."""
        return self.gs_client.update_approval_status(sheet_key, row_index, "No")
    
    def get_summary(self) -> Dict:
        """Get approval summary for all forms."""
        summary = {}
        for sheet_key in ['new_joinee', 'team_shifting', 'team_leave', 'team_rejoining', 'team_resign']:
            data = self.gs_client.get_all_data(sheet_key)
            summary[sheet_key] = {
                'total': len(data),
                'pending': len([d for d in data if d.get('Approval Status') == 'Pending']),
                'approved': len([d for d in data if d.get('Approval Status') == 'Yes']),
                'rejected': len([d for d in data if d.get('Approval Status') == 'No'])
            }
        return summary


# ========================== AIRFLOW COMPATIBLE FUNCTIONS ==========================

def new_joinee_task(**kwargs) -> Dict:
    """Airflow task for new joinee form submission."""
    handler = FormHandler()
    handler.gs_client.connect()
    return handler.submit_new_joinee(**kwargs)

def team_shifting_task(**kwargs) -> Dict:
    """Airflow task for team shifting form submission."""
    handler = FormHandler()
    handler.gs_client.connect()
    return handler.submit_team_shifting(**kwargs)

def team_leave_task(**kwargs) -> Dict:
    """Airflow task for team leave form submission."""
    handler = FormHandler()
    handler.gs_client.connect()
    return handler.submit_team_leave(**kwargs)

def team_rejoining_task(**kwargs) -> Dict:
    """Airflow task for team rejoining form submission."""
    handler = FormHandler()
    handler.gs_client.connect()
    return handler.submit_team_rejoining(**kwargs)

def team_resign_task(**kwargs) -> Dict:
    """Airflow task for team resign form submission."""
    handler = FormHandler()
    handler.gs_client.connect()
    return handler.submit_team_resign(**kwargs)

def get_approval_summary_task() -> Dict:
    """Airflow task to get approval summary."""
    gs_client = GoogleSheetsClient()
    gs_client.connect()
    manager = ApprovalManager(gs_client)
    return manager.get_summary()


# ========================== MAIN EXECUTION ==========================

if __name__ == "__main__":
    print("=" * 60)
    print("Counselling Team Management Module")
    print("=" * 60)
    print("\nThis module provides:")
    print("  - GoogleSheetsClient: Connect and manage Google Sheets")
    print("  - FormHandler: Submit and validate all form types")
    print("  - ApprovalManager: Manage approval workflows")
    print("  - Airflow-compatible task functions")
    print("\nRun test_counselling_forms.py for comprehensive tests.")
