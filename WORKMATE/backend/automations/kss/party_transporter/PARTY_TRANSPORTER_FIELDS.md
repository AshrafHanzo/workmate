# KSS Roadways - Party/Transporter Creation Automation

## Overview
This document lists all the fields that are automatically filled by the Party/Transporter Creation automation script for KSS Roadways.

---

## Form Tabs & Fields

The automation fills fields across **6 tabs** with a total of **35+ fields**:

---

### 📋 Tab 1: Contact (Default Tab)

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Type** | `ACM_ACT_CODE` | Dropdown | Party type (Transporter, Consignor, etc.) |
| 2 | **Name** | `ACM_NAME` | Text Input | Party/Company name |
| 3 | **Address** | `ACM_ADDRESS` | Text Input | Permanent address |
| 4 | **City** | `ACM_CTY_NAME` | Text Input | City name |
| 5 | **PIN** | `ACM_PINCODE` | Text Input | PIN/ZIP code |
| 6 | **State** | `ACM_STA_CODE` | Dropdown | State selection |
| 7 | **Country** | `ACM_CNT_CODE` | Dropdown | Country selection |
| 8 | **Contact Person** | `ACM_CONTACT` | Text Input | Contact person name |
| 9 | **Mobile** | `ACM_MOBILENO` | Text Input | Mobile number |
| 10 | **Email** | `ACM_EMAIL` | Text Input | Email address |

---

### 📍 Tab 2: Correspondence Address

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Same as Permanent** | Checkbox | Checkbox | If checked, copies permanent address |
| 2 | **Corr. Address** | `ACM_CRPADDRESS` | Text Input | Correspondence address |
| 3 | **Corr. PIN** | `ACM_CRPPINCODE` | Text Input | Correspondence PIN code |
| 4 | **Corr. City** | `ACM_CRPCTY_NAME` | Text Input | Correspondence city |
| 5 | **Corr. State** | `ACM_CRPSTA_CODE` | Dropdown | Correspondence state |
| 6 | **Corr. Country** | `ACM_CRPCNT_CODE` | Dropdown | Correspondence country |

---

### 🧾 Tab 3: GST

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Registration Type** | `ACM_GSTTYPE` | Dropdown | GST registration type |
| 2 | **GSTIN** | `ACM_GSTIN` | Text Input | GST Identification Number (API verified) |
| 3 | **GSTIN Verified** | Checkbox | Checkbox | Confirms GSTIN verification |

> **Note:** GSTIN is verified via **Appyflow Technologies GST API** before filling.

---

### 📑 Tab 4: TDS

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **PAN** | `ACM_PAN` | Text Input | PAN number (API verified) |
| 2 | **Name as per PAN** | `ACM_NAME_AS_PER_PAN` | Text Input | Name as registered in PAN |
| 3 | **PAN Verified** | Checkbox | Checkbox | Confirms PAN verification |
| 4 | **TDS Declaration** | Checkbox | Checkbox | TDS declaration checkbox |
| 5 | **Valid Upto** | `ACM_TDSVALIDUPTO` | Date | TDS validity date |
| 6 | **PAN Image** | File Upload | File | Upload PAN card image |
| 7 | **TDS Declaration Image** | File Upload | File | Upload TDS declaration document |

> **Note:** PAN is verified via **Sandbox LIVE API** before filling.

---

### ⚙️ Tab 5: General Detail

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Payment Base** | `ACM_PAYMENTBASE` | Dropdown | Payment base type |
| 2 | **Payment Terms (Days)** | `ACM_PAYTERMS` | Text Input | Number of payment term days |

---

### 🏦 Tab 6: Bank Detail

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Bank Name** | `ACB_BANK` | Text Input | Bank name |
| 2 | **Branch Name** | `ACB_BRANCH` | Text Input | Branch name |
| 3 | **Bank A/C No.** | `ACB_ACCOUNT` | Text Input | Bank account number |
| 4 | **Beneficiary Name** | `ACB_BENEFICIARY` | Text Input | Beneficiary name |
| 5 | **IFSC Code** | `ACB_IFSC` | Text Input | IFSC code (API verified) |
| 6 | **IFSC Verified** | Checkbox | Checkbox | Confirms IFSC verification |
| 7 | **Bank Mobile** | `ACB_MOBILENO` | Text Input | Mobile linked to bank |
| 8 | **Bank Email** | `ACB_EMAIL` | Text Input | Email linked to bank |
| 9 | **Cheque/Passbook Image** | File Upload | File | Upload cancelled cheque/passbook |

> **Note:** IFSC is verified via **Razorpay FREE API** before filling.

---

## Database Table: `party_entries`

| Column Name | Mapped Field | Tab |
|------------|--------------|-----|
| `id` | Internal ID | - |
| `party_type` | Type | Contact |
| `name` | Name | Contact |
| `address` | Address | Contact |
| `city` | City | Contact |
| `pin` | PIN | Contact |
| `state` | State | Contact |
| `country` | Country | Contact |
| `contact_person` | Contact Person | Contact |
| `mobile` | Mobile | Contact |
| `email` | Email | Contact |
| `same_as_permanent` | Same as Permanent | Corr. Address |
| `corr_address` | Corr. Address | Corr. Address |
| `corr_pin` | Corr. PIN | Corr. Address |
| `corr_city` | Corr. City | Corr. Address |
| `corr_state` | Corr. State | Corr. Address |
| `corr_country` | Corr. Country | Corr. Address |
| `registration_type` | Registration Type | GST |
| `gstin` | GSTIN | GST |
| `pan` | PAN | TDS |
| `name_as_per_pan` | Name as per PAN | TDS |
| `tds_declaration` | TDS Declaration | TDS |
| `tds_valid_upto` | Valid Upto | TDS |
| `pan_image_filename` | PAN Image | TDS |
| `tds_declaration_filename` | TDS Declaration Image | TDS |
| `payment_base` | Payment Base | General Detail |
| `payment_terms` | Payment Terms | General Detail |
| `bank_name` | Bank Name | Bank Detail |
| `branch_name` | Branch Name | Bank Detail |
| `bank_account` | Bank A/C No. | Bank Detail |
| `beneficiary_name` | Beneficiary Name | Bank Detail |
| `ifsc_code` | IFSC Code | Bank Detail |
| `bank_mobile` | Bank Mobile | Bank Detail |
| `bank_email` | Bank Email | Bank Detail |
| `cheque_image_filename` | Cheque/Passbook Image | Bank Detail |
| `is_processed` | Tracks if party has been processed | - |

---

## API Verifications

The automation includes **3 API verifications** before filling sensitive fields:

| Field | API Provider | Purpose |
|-------|-------------|---------|
| **GSTIN** | Appyflow Technologies GST API | Verifies GSTIN validity |
| **PAN** | Sandbox LIVE API | Verifies PAN validity and name match |
| **IFSC** | Razorpay FREE API | Verifies IFSC code and retrieves bank details |

---

## Field Type Summary

| Type | Count |
|------|-------|
| Text Input Fields | 22 |
| Dropdown Fields | 8 |
| Checkbox Fields | 5 |
| File Upload Fields | 3 |
| Date Fields | 1 |
| **Total** | **39** |

---

## Automation Flow

1. **Login** → KSS Roadways portal
2. **Navigate** → Masters → Parties → Party
3. **Fetch** → Get unprocessed party data from database
4. **Fill Contact Tab** → Name, address, contact details
5. **Fill Corr. Address Tab** → Same as permanent or separate address
6. **Fill GST Tab** → Registration type, GSTIN (with API verification)
7. **Fill TDS Tab** → PAN, TDS declaration, file uploads
8. **Fill General Detail Tab** → Payment base and terms
9. **Fill Bank Detail Tab** → Bank details, IFSC (with API verification)
10. **Mark Processed** → Update `is_processed = TRUE` in database

---

*Generated from: `automation.py` (1274 lines)*
