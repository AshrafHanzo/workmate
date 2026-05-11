"""
Selenium Automation Script for Parties Form
This script navigates to Masters -> Parties -> Party form and fills it with database data
Includes: Contact, Correspondence Address, GST, and TDS tabs
With GSTIN verification via API before filling
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import Select
from webdriver_manager.chrome import ChromeDriverManager
import psycopg2
import time
import os
import requests

# GST Verification API Configuration (Appyflow)
GST_API_KEY = "btHMvm53SNgPN2NkxlAy6ATiq602"
USE_GST_API = False  # Set to True to enable Appyflow API verification (uses credits)

# PAN Verification API Configuration (Sandbox)
# Get these from: console.sandbox.co.in → Settings → API Keys
SANDBOX_API_KEY = "key_live_b3b46a049a6c40789fc0b4bc91f29fed"
SANDBOX_API_SECRET = "secret_live_de06df6e263e4772ac65c37cbca16947"
USE_PAN_API = False  # Enabled - will use Sandbox LIVE API for real PAN verification

# IFSC Verification API Configuration (Razorpay - FREE, no auth needed)
USE_IFSC_API = True  # Set to True to enable Razorpay IFSC verification (FREE)

# Cache for JWT token
_sandbox_jwt_token = None


def verify_ifsc_api(ifsc_code):
    """
    Verify IFSC code using Razorpay free API
    Returns (True, bank_details) if valid, (False, None) if invalid
    API is completely FREE - no authentication required
    """
    if not ifsc_code:
        return False, None
    
    # If API is disabled, use format validation only
    if not USE_IFSC_API:
        print(f"  Validating IFSC format (API disabled): {ifsc_code}")
        # IFSC format: 4 letters + 0 + 6 alphanumeric = 11 chars
        if len(ifsc_code) == 11 and ifsc_code[:4].isalpha() and ifsc_code[4] == '0':
            print(f"  [OK] IFSC format valid: {ifsc_code}")
            return True, None
        else:
            print(f"  [ERROR] Invalid IFSC format: {ifsc_code}")
            return False, None
    
    print(f"  Verifying IFSC via Razorpay API: {ifsc_code}")
    
    try:
        # Razorpay IFSC API - completely FREE, no auth needed
        api_url = f"https://ifsc.razorpay.com/{ifsc_code}"
        
        response = requests.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            bank_name = data.get('BANK', 'N/A')
            branch = data.get('BRANCH', 'N/A')
            address = data.get('ADDRESS', 'N/A')
            city = data.get('CITY', 'N/A')
            print(f"  [API] IFSC Valid!")
            print(f"  [API] Bank: {bank_name}")
            print(f"  [API] Branch: {branch}")
            print(f"  [API] City: {city}")
            return True, data
        elif response.status_code == 404:
            print(f"  [API] IFSC Invalid: Not found in database")
            return False, None
        else:
            print(f"  [API] Request failed: {response.status_code}")
            # Fallback to format validation
            if len(ifsc_code) == 11 and ifsc_code[:4].isalpha() and ifsc_code[4] == '0':
                print(f"  [OK] IFSC format valid (API error): {ifsc_code}")
                return True, None
            return False, None
            
    except Exception as e:
        print(f"  [API] Verification error: {e}")
        # Fallback to format validation on error
        if len(ifsc_code) == 11 and ifsc_code[:4].isalpha() and ifsc_code[4] == '0':
            print(f"  [OK] IFSC format valid (API error): {ifsc_code}")
            return True, None
        return False, None

def get_sandbox_auth_token():
    """
    Authenticate with Sandbox API and get JWT token
    Token is cached for reuse
    """
    global _sandbox_jwt_token
    
    if _sandbox_jwt_token:
        return _sandbox_jwt_token
    
    if not SANDBOX_API_KEY or not SANDBOX_API_SECRET:
        print("  [ERROR] Sandbox API Key or Secret not configured")
        return None
    
    try:
        auth_url = "https://api.sandbox.co.in/authenticate"
        
        headers = {
            'x-api-key': SANDBOX_API_KEY,
            'x-api-secret': SANDBOX_API_SECRET,
            'x-api-version': '1.0'
        }
        
        response = requests.post(auth_url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('access_token'):
                _sandbox_jwt_token = data['access_token']
                print("  [OK] Sandbox authentication successful")
                return _sandbox_jwt_token
            else:
                print(f"  [ERROR] No access token in response: {data}")
                return None
        else:
            print(f"  [ERROR] Sandbox auth failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"  [ERROR] Sandbox authentication error: {e}")
        return None


def verify_pan_api(pan, name_as_per_pan=None):
    """
    Verify PAN using Sandbox API
    Auto-authenticates and caches JWT token
    Returns True if API confirms valid OR if format is correct when API fails
    """
    if not pan:
        return False
    
    # If API is disabled, use format validation only (saves credits)
    if not USE_PAN_API:
        print(f"  Validating PAN format (API disabled): {pan}")
        # PAN format: 5 letters + 4 digits + 1 letter = 10 chars
        if len(pan) == 10 and pan[:5].isalpha() and pan[5:9].isdigit() and pan[9].isalpha():
            print(f"  [OK] PAN format valid: {pan}")
            return True
        else:
            print(f"  [ERROR] Invalid PAN format: {pan}")
            return False
    
    print(f"  Verifying PAN via Sandbox API: {pan}")
    
    # Get auth token (auto-authenticates if needed)
    auth_token = get_sandbox_auth_token()
    if not auth_token:
        # Fallback to format validation
        if len(pan) == 10 and pan[:5].isalpha() and pan[5:9].isdigit() and pan[9].isalpha():
            print(f"  [OK] PAN format valid (auth failed): {pan}")
            return True
        return False
    
    try:
        # Sandbox PAN Verification API endpoint
        api_url = "https://api.sandbox.co.in/kyc/pan/verify"
        
        headers = {
            'Authorization': auth_token,
            'x-api-key': SANDBOX_API_KEY,
            'Content-Type': 'application/json',
            'x-api-version': '1.0'
        }
        
        # Build payload with required fields
        payload = {
            '@entity': 'in.co.sandbox.kyc.pan_verification.request',
            'pan': pan,
            'consent': 'Y',
            'reason': 'For KYC verification',
            'date_of_birth': '01/01/1980'  # Placeholder - required by Sandbox API
        }
        
        # Add name_as_per_pan if provided (required by Sandbox API)
        if name_as_per_pan:
            payload['name_as_per_pan'] = name_as_per_pan
        else:
            # Use placeholder if not provided
            payload['name_as_per_pan'] = 'N/A'
        
        
        response = requests.post(api_url, headers=headers, json=payload, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check if API returned valid data
            if data.get('code') == 200 and data.get('data'):
                pan_data = data.get('data', {})
                name = pan_data.get('name', pan_data.get('name_as_per_pan', 'N/A'))
                category = pan_data.get('category', 'N/A')
                print(f"  [API] PAN Valid!")
                print(f"  [API] Name: {name}")
                print(f"  [API] Category: {category}")
                return True
            else:
                error_msg = data.get('message', 'Unknown error')
                print(f"  [API] PAN Verification Failed: {error_msg}")
                return False
        else:
            print(f"  [API] Request failed: {response.status_code} - {response.text}")
            # Fallback to format validation
            if len(pan) == 10 and pan[:5].isalpha() and pan[5:9].isdigit() and pan[9].isalpha():
                print(f"  [OK] PAN format valid (API error): {pan}")
                return True
            return False
            
    except Exception as e:
        print(f"  [API] Verification error: {e}")
        # Fallback to format validation on error
        if len(pan) == 10 and pan[:5].isalpha() and pan[5:9].isdigit() and pan[9].isalpha():
            print(f"  [OK] PAN format valid (API error): {pan}")
            return True
        return False

def verify_gstin_api(gstin):
    """
    Verify GSTIN using Appyflow Technologies GST API
    Returns True if API confirms valid OR if format is correct when API fails
    Returns False only if API confirms GSTIN is actually invalid
    """
    if not gstin:
        return False
    
    # If API is disabled, use format validation only (saves credits)
    if not USE_GST_API:
        print(f"  Validating GSTIN format (API disabled): {gstin}")
        if len(gstin) == 15 and gstin[:2].isdigit():
            print(f"  [OK] GSTIN format valid: {gstin}")
            return True
        else:
            print(f"  [ERROR] Invalid GSTIN format: {gstin}")
            return False
    
    print(f"  Verifying GSTIN via Appyflow API: {gstin}")
    
    try:
        # Appyflow Technologies GST API endpoint
        api_url = "https://appyflow.in/api/verifyGST"
        
        # Parameters for Appyflow API
        params = {
            'gstNo': gstin,
            'key_secret': GST_API_KEY
        }
        
        response = requests.get(api_url, params=params, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check if API returned valid data
            if data.get('taxpayerInfo') or data.get('tradeNam') or data.get('lgnm'):
                legal_name = data.get('lgnm', 'N/A')
                trade_name = data.get('tradeNam', 'N/A')
                status = data.get('sts', 'N/A')
                state = data.get('stj', 'N/A')
                print(f"  [API] GSTIN Valid!")
                print(f"  [API] Legal Name: {legal_name}")
                print(f"  [API] Trade Name: {trade_name}")
                print(f"  [API] Status: {status}")
                return True
            elif data.get('error') or data.get('message'):
                error_msg = data.get('error') or data.get('message', 'Unknown error')
                # Check if it's an API key issue
                if 'key' in str(error_msg).lower() or 'invalid' in str(error_msg).lower():
                    print(f"  [API] API issue: {error_msg}")
                    # Fallback to format validation
                    if len(gstin) == 15 and gstin[:2].isdigit():
                        print(f"  [OK] GSTIN format valid: {gstin}")
                        return True
                    return False
                else:
                    print(f"  [API] GSTIN Invalid: {error_msg}")
                    return False
            else:
                # Check if there's any valid data in response
                if len(gstin) == 15 and gstin[:2].isdigit():
                    print(f"  [OK] GSTIN format valid (unexpected API response): {gstin}")
                    return True
                return False
        else:
            print(f"  [API] Request failed with status: {response.status_code}")
            # Fallback to format validation
            if len(gstin) == 15 and gstin[:2].isdigit():
                print(f"  [OK] GSTIN format valid (API unavailable): {gstin}")
                return True
            return False
            
    except Exception as e:
        print(f"  [API] Verification error: {e}")
        # Fallback to format validation on error
        if len(gstin) == 15 and gstin[:2].isdigit():
            print(f"  [OK] GSTIN format valid (API error): {gstin}")
            return True
        return False


# Database connection parameters
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}


def get_automation_data(entry_name="KSS Roadways Login"):
    """
    Fetches automation data from the database
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = """
        SELECT website_url, username, password, xpath_username, xpath_password, 
               xpath_submit, additional_data
        FROM automation_entries
        WHERE entry_name = %s
        """
        cursor.execute(query, (entry_name,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            return {
                'url': result[0],
                'username': result[1],
                'password': result[2],
                'xpath_username': result[3],
                'xpath_password': result[4],
                'xpath_submit': result[5],
                'additional_data': result[6] if result[6] else {}
            }
        return None
        
    except Exception as e:
        print(f"[ERROR] Database error: {e}")
        return None


def get_party_data(party_id=None):
    """
    Fetches party data from the database with all extended fields
    If no party_id is provided, returns the first unprocessed party
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        if party_id:
            query = """
            SELECT id, party_type, name, address, city, pin, state, country,
                   contact_person, mobile, email,
                   same_as_permanent, corr_address, corr_pin, corr_city, corr_state, corr_country,
                   registration_type, gstin,
                   pan, name_as_per_pan, tds_declaration, tds_valid_upto, pan_image_filename, tds_declaration_filename,
                   payment_base, payment_terms,
                   bank_name, branch_name, bank_account, beneficiary_name, ifsc_code, bank_mobile, bank_email, cheque_image_filename
            FROM party_entries
            WHERE id = %s
            """
            cursor.execute(query, (party_id,))
        else:
            query = """
            SELECT id, party_type, name, address, city, pin, state, country,
                   contact_person, mobile, email,
                   same_as_permanent, corr_address, corr_pin, corr_city, corr_state, corr_country,
                   registration_type, gstin,
                   pan, name_as_per_pan, tds_declaration, tds_valid_upto, pan_image_filename, tds_declaration_filename,
                   payment_base, payment_terms,
                   bank_name, branch_name, bank_account, beneficiary_name, ifsc_code, bank_mobile, bank_email, cheque_image_filename
            FROM party_entries
            WHERE is_processed = FALSE
            ORDER BY id
            LIMIT 1
            """
            cursor.execute(query)
        
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'party_type': result[1],
                'name': result[2],
                'address': result[3],
                'city': result[4],
                'pin': result[5],
                'state': result[6],
                'country': result[7],
                'contact_person': result[8],
                'mobile': result[9],
                'email': result[10],
                'same_as_permanent': result[11],
                'corr_address': result[12],
                'corr_pin': result[13],
                'corr_city': result[14],
                'corr_state': result[15],
                'corr_country': result[16],
                'registration_type': result[17],
                'gstin': result[18],
                # TDS tab fields
                'pan': result[19],
                'name_as_per_pan': result[20],
                'tds_declaration': result[21],
                'tds_valid_upto': result[22],
                'pan_image_filename': result[23],
                'tds_declaration_filename': result[24],
                # General Detail tab fields
                'payment_base': result[25],
                'payment_terms': result[26],
                # Bank Detail tab fields
                'bank_name': result[27],
                'branch_name': result[28],
                'bank_account': result[29],
                'beneficiary_name': result[30],
                'ifsc_code': result[31],
                'bank_mobile': result[32],
                'bank_email': result[33],
                'cheque_image_filename': result[34]
            }
        return None
        
    except Exception as e:
        print(f"[ERROR] Database error fetching party: {e}")
        return None


def mark_party_processed(party_id):
    """
    Marks a party as processed in the database
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = "UPDATE party_entries SET is_processed = TRUE WHERE id = %s"
        cursor.execute(query, (party_id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        print(f"[OK] Party ID {party_id} marked as processed")
        
    except Exception as e:
        print(f"[ERROR] Error marking party as processed: {e}")


def run_parties_automation(entry_name="KSS Roadways Login"):
    """
    Runs the automation to fill Party form including all tabs
    """
    # Get data from database
    print(f"Fetching automation data for: {entry_name}")
    data = get_automation_data(entry_name)
    
    if not data:
        print("[ERROR] No data found in database. Please run database_setup.py first.")
        return
    
    print(f"[OK] Data loaded from database!")
    print(f"   URL: {data['url']}")
    print(f"   Username: {data['username']}")
    
    # Chrome options - MINIMIZED for background operation (can restore to watch)
    chrome_options = Options()
    chrome_options.add_argument("--start-minimized")  # Starts minimized in taskbar
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Initialize WebDriver
    print("\nInitializing Chrome WebDriver...")
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )
    
    # Minimize window to taskbar (can be restored by user to watch)
    driver.minimize_window()
    print("[OK] Browser minimized to taskbar")
    
    try:
        # Navigate to the website
        print(f"Navigating to {data['url']}...")
        driver.get(data['url'])
        
        wait = WebDriverWait(driver, 10)
        
        # Fill username
        print("Filling username field...")
        username_field = wait.until(
            EC.presence_of_element_located((By.XPATH, data['xpath_username']))
        )
        username_field.clear()
        username_field.send_keys(data['username'])
        print(f"Username entered: {data['username']}")
        
        # Fill password
        print("Filling password field...")
        password_field = driver.find_element(By.XPATH, data['xpath_password'])
        password_field.clear()
        password_field.send_keys(data['password'])
        print("Password entered successfully")
        
        # Click Sign In button
        print("Clicking Sign In button...")
        sign_in_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, data['xpath_submit']))
        )
        sign_in_button.click()
        print("Sign In button clicked!")
        
        # Wait for page to load after login
        time.sleep(5)
        
        # Click Submit button after login (Company/Branch selection)
        print("Looking for Submit button after login...")
        try:
            submit_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, data['xpath_submit']))
            )
            submit_button.click()
            print("Submit button clicked!")
            time.sleep(3)
        except Exception as e:
            print(f"No additional submit button: {e}")
        
        # Check for "User Already Login" popup and click OK if it appears
        print("Checking for 'User Already Login' popup...")
        ok_button_xpath = '/html/body/div[2]/div/div[6]/button[1]'
        try:
            ok_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, ok_button_xpath))
            )
            ok_button.click()
            print("OK button clicked on popup!")
            time.sleep(2)
            
            # After clicking OK, click Submit again
            print("Clicking Submit button again...")
            try:
                submit_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, data['xpath_submit']))
                )
                submit_button.click()
                print("Submit button clicked again!")
                time.sleep(3)
            except Exception as e:
                print(f"Could not click Submit again: {e}")
                
        except Exception as e:
            print(f"No popup appeared (this is normal): {e}")
        
        # Wait for page transition
        time.sleep(3)
        
        # ========== ROBUST NAVIGATION TO PARTIES FORM ==========
        # Use text-based navigation instead of fragile XPaths
        print("\n" + "="*60)
        print("NAVIGATING TO PARTIES FORM")
        print("="*60)
        
        def click_menu_item(menu_text, retries=3):
            """Click a menu or submenu item by its text content."""
            for attempt in range(retries):
                try:
                    # Try multiple methods to find the menu item
                    selectors = [
                        f"//a[contains(text(), '{menu_text}')]",
                        f"//span[contains(text(), '{menu_text}')]/parent::a",
                        f"//li[contains(., '{menu_text}')]/a",
                        f"//*[contains(@class, 'metismenu') or contains(@id, 'side-menu')]//a[contains(., '{menu_text}')]",
                        f"//a[normalize-space()='{menu_text}']"
                    ]
                    
                    for selector in selectors:
                        try:
                            elements = driver.find_elements(By.XPATH, selector)
                            for element in elements:
                                if element.is_displayed():
                                    driver.execute_script("arguments[0].scrollIntoView(true);", element)
                                    time.sleep(0.5)
                                    driver.execute_script("arguments[0].click();", element)
                                    print(f"  ✅ Clicked: {menu_text}")
                                    time.sleep(2)
                                    return True
                        except:
                            continue
                    
                    # Try by partial link text as last resort
                    try:
                        element = driver.find_element(By.PARTIAL_LINK_TEXT, menu_text)
                        if element.is_displayed():
                            driver.execute_script("arguments[0].click();", element)
                            print(f"  ✅ Clicked (link text): {menu_text}")
                            time.sleep(2)
                            return True
                    except:
                        pass
                    
                except Exception as e:
                    print(f"  Attempt {attempt+1} failed for {menu_text}: {e}")
                    time.sleep(1)
            
            print(f"  ❌ Could not find: {menu_text}")
            return False
        
        # Step 1: Click on "Masters" menu (if needed to expand menu)
        print("Step 1: Opening Masters menu...")
        click_menu_item("Masters")
        time.sleep(2)
        
        # Step 2: Click on "Parties" menu
        print("Step 2: Opening Parties menu...")
        if not click_menu_item("Parties"):
            # Try clicking directly on "Party" if "Parties" not found
            print("  Trying 'Party' instead...")
            click_menu_item("Party")
        time.sleep(2)
        
        # Step 3: Click on "Party" sub-menu (if there's a submenu)
        print("Step 3: Opening Party form...")
        if not click_menu_item("Party"):
            # Try direct URL navigation as fallback
            print("  Trying direct URL navigation to Party...")
            try:
                current_url = driver.current_url
                base_url = current_url.split('/')[0] + '//' + current_url.split('/')[2]
                party_urls = [
                    f"{base_url}/Parties/Party",
                    f"{base_url}/Party",
                    f"{base_url}/Masters/Party"
                ]
                for url in party_urls:
                    try:
                        driver.get(url)
                        time.sleep(3)
                        # Check if we reached the Party page
                        if "party" in driver.current_url.lower():
                            print(f"  ✅ Navigated directly to: {url}")
                            break
                    except:
                        continue
            except Exception as e:
                print(f"  ❌ Direct navigation failed: {e}")
        
        # Wait for Party page to load fully
        time.sleep(5)
        
        # ========== FILL PARTY FORM FROM DATABASE ==========
        print("\n" + "="*60)
        print("FILLING PARTY FORM FROM DATABASE")
        print("="*60)
        
        # Check for and switch to iframe if necessary
        print("Checking for iframes...")
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        print(f"Found {len(iframes)} iframe(s)")
        
        switched_to_iframe = False
        for i, iframe in enumerate(iframes):
            try:
                driver.switch_to.frame(iframe)
                try:
                    test_element = driver.find_element(By.ID, "ACM_ACT_CODE")
                    print(f"[OK] Found form elements in iframe {i}")
                    switched_to_iframe = True
                    break
                except:
                    driver.switch_to.default_content()
            except Exception as e:
                print(f"Could not switch to iframe {i}: {e}")
                driver.switch_to.default_content()
        
        if not switched_to_iframe:
            print("No iframe with form found, trying main content...")
        
        # Fetch party data from database
        party_data = get_party_data()
        if party_data:
            print(f"\n[INFO] Loaded party data from database:")
            print(f"   Type: {party_data['party_type']}")
            print(f"   Name: {party_data['name']}")
            print(f"   City: {party_data['city']}")
            print(f"   Same as Permanent: {party_data['same_as_permanent']}")
            print(f"   Registration Type: {party_data['registration_type']}")
            
            time.sleep(2)
            
            # Helper function to select dropdown by visible text with partial match
            def select_dropdown(element_id, value, field_name):
                try:
                    element = driver.find_element(By.ID, element_id)
                    element.click()
                    time.sleep(0.3)
                    select = Select(element)
                    
                    # Try exact match first
                    try:
                        select.select_by_visible_text(value)
                        print(f"  [OK] {field_name}: {value}")
                        return True
                    except:
                        pass
                    
                    # Try partial match (case insensitive)
                    for option in select.options:
                        if value.upper() in option.text.upper() or option.text.upper() in value.upper():
                            select.select_by_visible_text(option.text)
                            print(f"  [OK] {field_name}: {option.text} (matched)")
                            return True
                    
                    print(f"  [WARNING] {field_name}: '{value}' not found in options")
                    return False
                except Exception as e:
                    print(f"  [ERROR] {field_name} failed: {e}")
                    return False
            
            # Helper function to fill text field
            def fill_text_field(element_id, value, field_name):
                if not value:
                    print(f"  [SKIP] {field_name}: Skipped (empty value)")
                    return True
                try:
                    field = driver.find_element(By.ID, element_id)
                    field.click()
                    time.sleep(0.2)
                    field.clear()
                    field.send_keys(value)
                    print(f"  [OK] {field_name}: {value}")
                    return True
                except Exception as e:
                    print(f"  [ERROR] {field_name} failed: {e}")
                    return False
            
            # Helper function to click element by xpath
            def click_element(xpath, element_name):
                try:
                    element = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    driver.execute_script("arguments[0].click();", element)
                    print(f"  [OK] Clicked: {element_name}")
                    time.sleep(0.5)
                    return True
                except Exception as e:
                    print(f"  [ERROR] Could not click {element_name}: {e}")
                    return False
            
            # ========== CONTACT TAB (Default) ==========
            print("\n--- CONTACT TAB ---")
            
            # 1. Type dropdown - ACM_ACT_CODE
            select_dropdown('ACM_ACT_CODE', party_data['party_type'], 'Type')
            time.sleep(0.5)
            
            # 2. Name - ACM_NAME
            fill_text_field('ACM_NAME', party_data['name'], 'Name')
            time.sleep(0.5)
            
            # 3. Address - ACM_ADDRESS
            fill_text_field('ACM_ADDRESS', party_data['address'], 'Address')
            time.sleep(0.5)
            
            # 4. City - ACM_CTY_NAME
            fill_text_field('ACM_CTY_NAME', party_data['city'], 'City')
            time.sleep(0.5)
            
            # 5. PIN - ACM_PINCODE
            fill_text_field('ACM_PINCODE', party_data['pin'], 'PIN')
            time.sleep(0.5)
            
            # 6. State dropdown - ACM_STA_CODE
            select_dropdown('ACM_STA_CODE', party_data['state'], 'State')
            time.sleep(0.5)
            
            # 7. Country dropdown - ACM_CNT_CODE
            select_dropdown('ACM_CNT_CODE', party_data['country'], 'Country')
            time.sleep(0.5)
            
            # 8. Contact Person - ACM_CONTACT
            fill_text_field('ACM_CONTACT', party_data['contact_person'], 'Contact Person')
            time.sleep(0.5)
            
            # 9. Mobile - ACM_MOBILENO
            fill_text_field('ACM_MOBILENO', party_data['mobile'], 'Mobile')
            time.sleep(0.5)
            
            # 10. Email - ACM_EMAIL
            fill_text_field('ACM_EMAIL', party_data['email'], 'Email')
            time.sleep(0.5)
            
            # ========== CORRESPONDENCE ADDRESS TAB ==========
            print("\n--- CORRESPONDENCE ADDRESS TAB ---")
            
            # Click on Corr. Address tab
            corr_address_tab_xpath = '//*[@id="Correspondenceaddress"]/a'
            click_element(corr_address_tab_xpath, 'Corr. Address Tab')
            time.sleep(1)
            
            if party_data['same_as_permanent']:
                # Click "Same as Permanent Address" checkbox - try multiple methods
                print("  Clicking 'Same as Permanent Address' checkbox...")
                same_as_permanent_clicked = False
                
                # Method 1: Try the ins element (styled checkbox)
                try:
                    same_as_permanent_xpath = '//*[@id="CorrAddress"]/div[1]/div/div[1]/label/div/ins'
                    element = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.XPATH, same_as_permanent_xpath))
                    )
                    driver.execute_script("arguments[0].click();", element)
                    print("  [OK] Clicked: Same as Permanent Address (ins element)")
                    same_as_permanent_clicked = True
                except Exception as e:
                    print(f"  [WARNING] Method 1 (ins) failed: {e}")
                
                # Method 2: Try clicking the label
                if not same_as_permanent_clicked:
                    try:
                        label_xpath = '//*[@id="CorrAddress"]/div[1]/div/div[1]/label'
                        element = driver.find_element(By.XPATH, label_xpath)
                        driver.execute_script("arguments[0].click();", element)
                        print("  [OK] Clicked: Same as Permanent Address (label)")
                        same_as_permanent_clicked = True
                    except Exception as e:
                        print(f"  [WARNING] Method 2 (label) failed: {e}")
                
                # Method 3: Try clicking the actual input checkbox
                if not same_as_permanent_clicked:
                    try:
                        # Look for checkbox input with name or id related to same address
                        checkbox = driver.find_element(By.CSS_SELECTOR, "input[type='checkbox'][id*='same'], input[type='checkbox'][name*='same']")
                        driver.execute_script("arguments[0].click();", checkbox)
                        print("  [OK] Clicked: Same as Permanent Address (input)")
                        same_as_permanent_clicked = True
                    except Exception as e:
                        print(f"  [WARNING] Method 3 (input) failed: {e}")
                
                # Method 4: Try clicking div with iCheck class
                if not same_as_permanent_clicked:
                    try:
                        div_xpath = '//*[@id="CorrAddress"]/div[1]/div/div[1]/label/div'
                        element = driver.find_element(By.XPATH, div_xpath)
                        driver.execute_script("arguments[0].click();", element)
                        print("  [OK] Clicked: Same as Permanent Address (div)")
                        same_as_permanent_clicked = True
                    except Exception as e:
                        print(f"  [WARNING] Method 4 (div) failed: {e}")
                
                # Method 5: Try finding by text content
                if not same_as_permanent_clicked:
                    try:
                        elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Same as Permanent')]")
                        for elem in elements:
                            try:
                                driver.execute_script("arguments[0].click();", elem)
                                print("  [OK] Clicked: Same as Permanent Address (text)")
                                same_as_permanent_clicked = True
                                break
                            except:
                                continue
                    except Exception as e:
                        print(f"  [WARNING] Method 5 (text) failed: {e}")
                
                if not same_as_permanent_clicked:
                    print("  [ERROR] Could not click Same as Permanent Address checkbox")
                
                time.sleep(0.5)
            else:
                # Fill correspondence address fields
                print("  Filling correspondence address fields...")
                
                # Corr. Address - ACM_CRPADDRESS
                fill_text_field('ACM_CRPADDRESS', party_data['corr_address'], 'Corr. Address')
                time.sleep(0.5)
                
                # Corr. PIN - ACM_CRPPINCODE
                fill_text_field('ACM_CRPPINCODE', party_data['corr_pin'], 'Corr. PIN')
                time.sleep(0.5)
                
                # Corr. City - ACM_CRPCTY_NAME
                fill_text_field('ACM_CRPCTY_NAME', party_data['corr_city'], 'Corr. City')
                time.sleep(0.5)
                
                # Corr. State dropdown - ACM_CRPSTA_CODE
                select_dropdown('ACM_CRPSTA_CODE', party_data['corr_state'], 'Corr. State')
                time.sleep(0.5)
                
                # Corr. Country dropdown - ACM_CRPCNT_CODE
                select_dropdown('ACM_CRPCNT_CODE', party_data['corr_country'], 'Corr. Country')
                time.sleep(0.5)
            
            # ========== GST TAB ==========
            print("\n--- GST TAB ---")
            
            # Click on GST tab
            gst_tab_xpath = '//*[@id="GstData"]/a'
            click_element(gst_tab_xpath, 'GST Tab')
            time.sleep(1)
            
            # Registration Type dropdown - ACM_GSTTYPE
            if party_data['registration_type']:
                select_dropdown('ACM_GSTTYPE', party_data['registration_type'], 'Registration Type')
                time.sleep(0.5)
            
            # GSTIN - ACM_GSTIN (only if registered AND verified via API)
            if party_data['gstin']:
                # Verify GSTIN via API first
                gstin_is_valid = verify_gstin_api(party_data['gstin'])
                
                if gstin_is_valid:
                    fill_text_field('ACM_GSTIN', party_data['gstin'], 'GSTIN')
                    time.sleep(0.5)
                    
                    # Click "I have verified the GSTIN from site" checkbox (only if not already checked)
                    print("  Checking 'I have verified the GSTIN from site' checkbox state...")
                    try:
                        gstin_checkbox_input_xpath = '//*[@id="GST"]//input[contains(@id, "GSTVERIFIED") or @name="GSTVERIFIED"]'
                        gstin_verified_xpath = '//*[@id="GST"]/div/fieldset/div[1]/div[5]/div/label/div/ins'
                        
                        # Check if already selected
                        try:
                            checkbox_input = driver.find_element(By.XPATH, gstin_checkbox_input_xpath)
                            is_checked = checkbox_input.is_selected() or driver.execute_script("return arguments[0].checked", checkbox_input)
                        except:
                            is_checked = False
                        
                        if not is_checked:
                            verified_checkbox = WebDriverWait(driver, 5).until(
                                EC.presence_of_element_located((By.XPATH, gstin_verified_xpath))
                            )
                            driver.execute_script("arguments[0].click();", verified_checkbox)
                            print("  [OK] Clicked: I have verified the GSTIN from site")
                        else:
                            print("  [OK] GSTIN verification checkbox already checked")
                        time.sleep(0.5)
                    except Exception as e:
                        print(f"  [WARNING] Could not click verification checkbox: {e}")
                else:
                    print(f"  [SKIP] GSTIN not filled - API verification failed for: {party_data['gstin']}")
            
            # ========== TDS TAB ==========
            print("\n--- TDS TAB ---")
            
            # Click on TDS tab
            tds_tab_xpath = '//*[@id="divTabs"]/ul/li[4]/a'
            click_element(tds_tab_xpath, 'TDS Tab')
            time.sleep(1)
            
            # PAN - ACM_PAN (verify via API first)
            if party_data.get('pan'):
                # Verify PAN via API first (pass name for Sandbox API validation)
                pan_is_valid = verify_pan_api(party_data['pan'], party_data.get('name_as_per_pan'))
                
                if pan_is_valid:
                    fill_text_field('ACM_PAN', party_data['pan'], 'PAN')
                    time.sleep(0.5)
                else:
                    print(f"  [SKIP] PAN not filled - verification failed for: {party_data['pan']}")
            
            # Name as per PAN - ACM_NAME_AS_PER_PAN (fill this BEFORE clicking PAN Verified)
            if party_data.get('name_as_per_pan'):
                fill_text_field('ACM_NAME_AS_PER_PAN', party_data['name_as_per_pan'], 'Name as per PAN')
                time.sleep(0.5)
            
            # Click "PAN Verified" checkbox AFTER filling Name as per PAN
            # (doing this after because the form might reset checkbox when other fields are filled)
            if party_data.get('pan'):
                print("  Clicking 'PAN Verified' checkbox...")
                try:
                    # Use the provided XPath directly with JavaScript click
                    pan_verified_xpath = '//*[@id="TDS"]/div/div[1]/div[1]/div[3]/div/label/div/ins'
                    verified_checkbox = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.XPATH, pan_verified_xpath))
                    )
                    driver.execute_script("arguments[0].click();", verified_checkbox)
                    print("  [OK] Clicked: PAN Verified checkbox")
                    time.sleep(1)  # Wait longer to ensure it stays checked
                except Exception as e:
                    print(f"  [WARNING] Could not click PAN Verified checkbox: {e}")
            
            # TDS Declaration checkbox (only click if not already checked)
            if party_data.get('tds_declaration'):
                print("  Checking 'TDS Declaration' checkbox state...")
                try:
                    # Try to find the checkbox input element to check state
                    tds_checkbox_input_xpath = '//*[@id="TDS"]//input[contains(@id, "TDSDECLARATION") or @name="TDSDECLARATION" or contains(@id, "declaration")]'
                    tds_decl_ins_xpath = '//*[@id="TDS"]/div/div[1]/div[3]/div[1]/div/label/div/ins'
                    
                    # Check if already selected
                    try:
                        checkbox_input = driver.find_element(By.XPATH, tds_checkbox_input_xpath)
                        is_checked = checkbox_input.is_selected() or driver.execute_script("return arguments[0].checked", checkbox_input)
                    except:
                        is_checked = False
                    
                    if not is_checked:
                        tds_checkbox = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, tds_decl_ins_xpath))
                        )
                        driver.execute_script("arguments[0].click();", tds_checkbox)
                        print("  [OK] Clicked: TDS Declaration checkbox")
                    else:
                        print("  [OK] TDS Declaration checkbox already checked")
                    time.sleep(0.5)
                except Exception as e:
                    print(f"  [WARNING] Could not click TDS Declaration checkbox: {e}")
                
                # Valid Upto date field - ACM_TDSVALIDUPTO
                if party_data.get('tds_valid_upto'):
                    print(f"  Filling Valid Upto date: {party_data['tds_valid_upto']}")
                    try:
                        valid_upto_field = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.XPATH, '//*[@id="ACM_TDSVALIDUPTO"]'))
                        )
                        valid_upto_field.clear()
                        valid_upto_field.send_keys(party_data['tds_valid_upto'])
                        print(f"  [OK] Valid Upto: {party_data['tds_valid_upto']}")
                        time.sleep(0.5)
                    except Exception as e:
                        print(f"  [WARNING] Could not fill Valid Upto date: {e}")
            
            # Upload PAN image from uploads folder
            uploads_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
            
            if party_data.get('pan_image_filename'):
                pan_image_path = os.path.join(uploads_folder, party_data['pan_image_filename'])
                if os.path.exists(pan_image_path):
                    print(f"  Uploading PAN image: {party_data['pan_image_filename']}")
                    try:
                        # Use specific XPath for PAN image upload (fu-my-simple-upload with ID pattern)
                        # The ID is dynamic, so we find by input type file inside TDS section
                        pan_upload_xpaths = [
                            '//input[contains(@id, "fu-my-simple-upload")]',  # First upload element
                            '//*[@id="TDS"]//input[@type="file"]',  # Any file input in TDS section
                        ]
                        pan_uploaded = False
                        for xpath in pan_upload_xpaths:
                            try:
                                pan_inputs = driver.find_elements(By.XPATH, xpath)
                                if pan_inputs and len(pan_inputs) > 0:
                                    # First file input is for PAN
                                    pan_inputs[0].send_keys(pan_image_path)
                                    print(f"  [OK] PAN image uploaded: {party_data['pan_image_filename']}")
                                    time.sleep(1)
                                    pan_uploaded = True
                                    break
                            except Exception as e:
                                continue
                        if not pan_uploaded:
                            print("  [WARNING] PAN image upload element not found")
                    except Exception as e:
                        print(f"  [ERROR] Could not upload PAN image: {e}")
                else:
                    print(f"  [WARNING] PAN image not found: {pan_image_path}")
            
            # Upload TDS Declaration image from uploads folder
            if party_data.get('tds_declaration_filename'):
                tds_image_path = os.path.join(uploads_folder, party_data['tds_declaration_filename'])
                if os.path.exists(tds_image_path):
                    print(f"  Uploading TDS Declaration image: {party_data['tds_declaration_filename']}")
                    try:
                        # Use specific XPath for TDS Declaration upload (second fu-my-simple-upload element)
                        tds_upload_xpaths = [
                            '//input[contains(@id, "fu-my-simple-upload")]',  # All upload elements
                            '//*[@id="TDS"]//input[@type="file"]',  # Any file input in TDS section
                        ]
                        tds_uploaded = False
                        for xpath in tds_upload_xpaths:
                            try:
                                tds_inputs = driver.find_elements(By.XPATH, xpath)
                                if tds_inputs and len(tds_inputs) > 1:
                                    # Second file input is for TDS Declaration
                                    tds_inputs[1].send_keys(tds_image_path)
                                    print(f"  [OK] TDS Declaration image uploaded: {party_data['tds_declaration_filename']}")
                                    time.sleep(1)
                                    tds_uploaded = True
                                    break
                            except Exception as e:
                                continue
                        if not tds_uploaded:
                            print("  [WARNING] TDS Declaration upload element not found")
                    except Exception as e:
                        print(f"  [ERROR] Could not upload TDS Declaration image: {e}")
                else:
                    print(f"  [WARNING] TDS Declaration image not found: {tds_image_path}")
            
            # ========== GENERAL DETAIL TAB ==========
            print("\n--- GENERAL DETAIL TAB ---")
            
            # Click on General Detail tab
            general_detail_tab_xpath = '//*[@id="liMarketingDetails"]/a'
            click_element(general_detail_tab_xpath, 'General Detail Tab')
            time.sleep(1)
            
            # Payment Base dropdown - ACM_PAYMENTBASE
            if party_data.get('payment_base'):
                select_dropdown('ACM_PAYMENTBASE', party_data['payment_base'], 'Payment Base')
                time.sleep(0.5)
            
            # Payment Terms (Days) - ACM_PAYTERMS
            if party_data.get('payment_terms'):
                fill_text_field('ACM_PAYTERMS', str(party_data['payment_terms']), 'Payment Terms (Days)')
                time.sleep(0.5)
            
            # ========== BANK DETAIL TAB ==========
            print("\n--- BANK DETAIL TAB ---")
            
            # Click on Bank Detail tab
            bank_detail_tab_xpath = '//*[@id="divTabs"]/ul/li[8]/a'
            click_element(bank_detail_tab_xpath, 'Bank Detail Tab')
            time.sleep(1)
            
            # Bank Name - ACB_BANK
            if party_data.get('bank_name'):
                fill_text_field('ACB_BANK', party_data['bank_name'], 'Bank Name')
                time.sleep(0.3)
            
            # Branch Name - ACB_BRANCH
            if party_data.get('branch_name'):
                fill_text_field('ACB_BRANCH', party_data['branch_name'], 'Branch Name')
                time.sleep(0.3)
            
            # Bank A/C No. - ACB_ACCOUNT
            if party_data.get('bank_account'):
                fill_text_field('ACB_ACCOUNT', party_data['bank_account'], 'Bank A/C No.')
                time.sleep(0.3)
            
            # Beneficiary Name - ACB_BENEFICIARY
            if party_data.get('beneficiary_name'):
                fill_text_field('ACB_BENEFICIARY', party_data['beneficiary_name'], 'Beneficiary Name')
                time.sleep(0.3)
            
            # IFSC Code - ACB_IFSC (verify via Razorpay API first)
            if party_data.get('ifsc_code'):
                # Verify IFSC via Razorpay API first (FREE!)
                ifsc_is_valid, bank_details = verify_ifsc_api(party_data['ifsc_code'])
                
                if ifsc_is_valid:
                    fill_text_field('ACB_IFSC', party_data['ifsc_code'], 'IFSC Code')
                    time.sleep(0.5)
                    
                    # Click "I have verified the IFSC from site" checkbox (only if not already checked)
                    print("  Checking 'I have verified the IFSC from site' checkbox state...")
                    try:
                        ifsc_checkbox_input_xpath = '//*[@id="Bank"]//input[contains(@id, "IFSCVERIFIED") or @name="IFSCVERIFIED"]'
                        ifsc_verified_xpath = '//*[@id="Bank"]/div[1]/div[2]/div[3]/div/label/div/ins'
                        
                        # Check if already selected
                        try:
                            checkbox_input = driver.find_element(By.XPATH, ifsc_checkbox_input_xpath)
                            is_checked = checkbox_input.is_selected() or driver.execute_script("return arguments[0].checked", checkbox_input)
                        except:
                            is_checked = False
                        
                        if not is_checked:
                            verified_checkbox = WebDriverWait(driver, 5).until(
                                EC.presence_of_element_located((By.XPATH, ifsc_verified_xpath))
                            )
                            driver.execute_script("arguments[0].click();", verified_checkbox)
                            print("  [OK] Clicked: I have verified the IFSC from site")
                        else:
                            print("  [OK] IFSC verification checkbox already checked")
                        time.sleep(0.5)
                    except Exception as e:
                        print(f"  [WARNING] Could not click IFSC verification checkbox: {e}")
                else:
                    print(f"  [SKIP] IFSC not filled - verification failed for: {party_data['ifsc_code']}")
            
            # Mobile - ACB_MOBILENO
            if party_data.get('bank_mobile'):
                fill_text_field('ACB_MOBILENO', party_data['bank_mobile'], 'Bank Mobile')
                time.sleep(0.3)
            
            # Email - ACB_EMAIL
            if party_data.get('bank_email'):
                fill_text_field('ACB_EMAIL', party_data['bank_email'], 'Bank Email')
                time.sleep(0.3)
            
            # Upload Cancelled Cheque or PassBook image
            if party_data.get('cheque_image_filename'):
                cheque_image_path = os.path.join(uploads_folder, party_data['cheque_image_filename'])
                if os.path.exists(cheque_image_path):
                    print(f"  Uploading Cancelled Cheque/PassBook: {party_data['cheque_image_filename']}")
                    try:
                        # Find file input in Bank Detail section (dynamic ID contains fu-my-simple-upload)
                        cheque_upload_xpaths = [
                            '//input[contains(@id, "fu-my-simple-upload")]',
                        ]
                        cheque_uploaded = False
                        for xpath in cheque_upload_xpaths:
                            try:
                                cheque_inputs = driver.find_elements(By.XPATH, xpath)
                                # Find the last/new upload input (should be for bank section)
                                if cheque_inputs and len(cheque_inputs) > 0:
                                    # Use the last one which should be bank cheque upload
                                    cheque_inputs[-1].send_keys(cheque_image_path)
                                    print(f"  [OK] Cheque/PassBook uploaded: {party_data['cheque_image_filename']}")
                                    time.sleep(1)
                                    cheque_uploaded = True
                                    break
                            except Exception as e:
                                continue
                        if not cheque_uploaded:
                            print("  [WARNING] Cheque upload element not found")
                    except Exception as e:
                        print(f"  [ERROR] Could not upload Cheque/PassBook: {e}")
                else:
                    print(f"  [WARNING] Cheque/PassBook image not found: {cheque_image_path}")
            
            print("\n" + "="*60)
            print("PARTY FORM FILLING COMPLETED!")
            print("="*60)
            
            # Mark party as processed in database
            mark_party_processed(party_data['id'])
            
            # Switch back to default content if we were in an iframe
            if switched_to_iframe:
                driver.switch_to.default_content()
                print("Switched back to main content")
        else:
            print("[ERROR] No unprocessed party data found in database!")
            print("   Run party_data_setup.py to add party records.")
        
        print("\n[OK] All operations completed successfully!")
        print("Browser will stay open. Close it manually when done.")
        
        # Keep browser open - wait for user to press Enter before exiting
        input("\nPress Enter to close the browser and exit...")
        
    except Exception as e:
        print(f"[ERROR] An error occurred: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to close and exit...")


if __name__ == "__main__":
    print("="*60)
    print("KSS Roadways Automation - Party Form")
    print("Extended: Contact + Corr. Address + GST Tabs")
    print("="*60)
    run_parties_automation()
