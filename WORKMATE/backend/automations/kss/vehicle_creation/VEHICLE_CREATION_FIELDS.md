# KSS Roadways - Vehicle Creation Automation

## Overview
This document lists all the fields that are automatically filled by the Vehicle Creation automation script for KSS Roadways.

---

## Form Fields

The automation fills **14 fields** in the vehicle creation form:

| # | Field Name | Element ID | Type | Description |
|---|-----------|-----------|------|-------------|
| 1 | **Vehicle No (Part 1)** | `VHL_REGNO2` | Text Input | First part of the vehicle registration number (e.g., "TN") |
| 2 | **Vehicle No (Part 2)** | Auto (via Tab) | Text Input | Second part of the vehicle registration number (e.g., "38AK2345") |
| 3 | **Load Type** | `VHL_LDT_CODE` | Dropdown | Type of load the vehicle can carry |
| 4 | **Registration Date** | `VHL_REGDATE` | Date | Vehicle registration date |
| 5 | **Mfg. Year** | `VHL_MAKE` | Dropdown | Manufacturing year of the vehicle |
| 6 | **Month** | `VHL_MONTH` | Dropdown | Manufacturing month |
| 7 | **Vehicle Type** | `VHL_VHLTYPE` | Dropdown | Type of vehicle |
| 8 | **Ownership** | `VHL_OWNERSHIP` | Dropdown | Ownership status (Own/Attached/Hire) |
| 9 | **Model** | `VHL_VMOD_CODE` | Dropdown | Vehicle model |
| 10 | **Owner Name** | `VHL_OWN_NAME` | Text Input | Name of the vehicle owner |
| 11 | **RTO Type** | `VHL_RTOTYPE` | Dropdown | Regional Transport Office type |
| 12 | **Valid Upto** | `VHL_REGVALIDITY` | Date | Registration validity date |
| 13 | **Current ODM** | `VHL_ODOMETER` | Text Input | Current odometer reading |
| 14 | **Wheels** | `VHL_NOWHEELS` | Text Input | Number of wheels |

---

## Database Table: `vehicle_entries`

The automation reads vehicle data from the PostgreSQL database table `vehicle_entries` with the following columns:

| Column Name | Mapped Field |
|------------|--------------|
| `id` | Internal ID |
| `vehicle_no_1` | Vehicle No (Part 1) |
| `vehicle_no_2` | Vehicle No (Part 2) |
| `load_type` | Load Type |
| `registration_date` | Registration Date |
| `mfg_year` | Mfg. Year |
| `month` | Month |
| `vehicle_type` | Vehicle Type |
| `trolley_no` | Trolley Number (Not currently used in form) |
| `ownership` | Ownership |
| `model` | Model |
| `owner_name` | Owner Name |
| `rto_type` | RTO Type |
| `valid_upto` | Valid Upto |
| `current_odm` | Current ODM |
| `service_type` | Service Type |
| `wheels` | Wheels |
| `is_processed` | Tracks if vehicle has been processed |

---

## Field Types

### Text Input Fields (4)
- Vehicle No (Part 1)
- Vehicle No (Part 2)
- Owner Name
- Current ODM
- Wheels

### Dropdown Fields (8)
- Load Type
- Mfg. Year
- Month
- Vehicle Type
- Ownership
- Model
- RTO Type
- Service Type

### Date Fields (2)
- Registration Date
- Valid Upto

---

## Automation Flow

1. **Login** → KSS Roadways portal
2. **Navigate** → Masters → General Master → Vehicle
3. **Fetch** → Get unprocessed vehicle data from database
4. **Fill Form** → Populate all 14 fields
5. **Mark Processed** → Update `is_processed = TRUE` in database

---

*Generated from: `automation.py`*
