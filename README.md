# KSS MasterEntry Automation

Selenium automation scripts for KSS Roadways master entry forms.

## Features

### Party Form Automation (`parties_automation.py`)
Automates the complete party form with 6 tabs:
- **Contact Tab**: Party details, address, contact information
- **Correspondence Address Tab**: Same as permanent address option
- **GST Tab**: Registration type, GSTIN with format validation
- **TDS Tab**: PAN verification via Sandbox API, name matching, TDS declaration, image uploads
- **General Detail Tab**: Payment base, payment terms
- **Bank Detail Tab**: IFSC verification via Razorpay API, bank details, cheque image upload

### API Integrations
| API | Provider | Purpose | Cost |
|-----|----------|---------|------|
| PAN Verification | Sandbox.co.in | Verify PAN card details | Paid (1000 free) |
| IFSC Verification | Razorpay | Verify bank IFSC codes | FREE |
| GST Verification | Appyflow | Verify GSTIN (disabled) | Paid |

## Setup

### 1. Install Dependencies
```bash
pip install selenium webdriver-manager psycopg2-binary requests
```

### 2. Configure Database
Update `DB_CONFIG` in the scripts with your PostgreSQL credentials.

### 3. Setup Sample Data
```bash
python party_data_setup.py
```

### 4. Run Automation
```bash
python parties_automation.py
```

## API Configuration

Edit lines 22-33 in `parties_automation.py`:

```python
# GST API (Appyflow)
USE_GST_API = False  # Set True to enable

# PAN API (Sandbox)
SANDBOX_API_KEY = "your_key"
SANDBOX_API_SECRET = "your_secret"
USE_PAN_API = True

# IFSC API (Razorpay - FREE)
USE_IFSC_API = True
```

## Files

| File | Description |
|------|-------------|
| `parties_automation.py` | Main party form automation |
| `party_data_setup.py` | Database setup for party data |
| `login_automation_db.py` | Vehicle form automation |
| `vehicle_data_setup.py` | Database setup for vehicle data |
| `database_setup.py` | Initial database setup |
| `uploads/` | Folder for PAN, TDS, cheque images |

## License
Private - For internal use only
