"""
Selenium Automation Script with Database Integration
This script reads automation data from PostgreSQL database and fills the vehicle form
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
import json
import time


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
        print(f"❌ Database error: {e}")
        return None


def get_vehicle_data(vehicle_id=None):
    """
    Fetches vehicle data from the database with all extended fields
    If no vehicle_id is provided, returns the first unprocessed vehicle
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        if vehicle_id:
            query = """
            SELECT id, vehicle_no_1, vehicle_no_2, load_type, registration_date, mfg_year,
                   month, vehicle_type, trolley_no, ownership, model, owner_name,
                   rto_type, valid_upto, current_odm, service_type, wheels
            FROM vehicle_entries
            WHERE id = %s
            """
            cursor.execute(query, (vehicle_id,))
        else:
            query = """
            SELECT id, vehicle_no_1, vehicle_no_2, load_type, registration_date, mfg_year,
                   month, vehicle_type, trolley_no, ownership, model, owner_name,
                   rto_type, valid_upto, current_odm, service_type, wheels
            FROM vehicle_entries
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
                'vehicle_no_1': result[1],
                'vehicle_no_2': result[2],
                'load_type': result[3],
                'registration_date': result[4],
                'mfg_year': result[5],
                'month': result[6],
                'vehicle_type': result[7],
                'trolley_no': result[8],
                'ownership': result[9],
                'model': result[10],
                'owner_name': result[11],
                'rto_type': result[12],
                'valid_upto': result[13],
                'current_odm': result[14],
                'service_type': result[15],
                'wheels': result[16]
            }
        return None
        
    except Exception as e:
        print(f"❌ Database error fetching vehicle: {e}")
        return None


def mark_vehicle_processed(vehicle_id):
    """
    Marks a vehicle as processed in the database
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        query = "UPDATE vehicle_entries SET is_processed = TRUE WHERE id = %s"
        cursor.execute(query, (vehicle_id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        print(f"✅ Vehicle ID {vehicle_id} marked as processed")
        
    except Exception as e:
        print(f"❌ Error marking vehicle as processed: {e}")


def run_automation(entry_name="KSS Roadways Login"):
    """
    Runs the automation using data from the database
    """
    # Get data from database
    print(f"Fetching automation data for: {entry_name}")
    data = get_automation_data(entry_name)
    
    if not data:
        print("❌ No data found in database. Please run database_setup.py first.")
        return
    
    print(f"✅ Data loaded from database!")
    print(f"   URL: {data['url']}")
    print(f"   Username: {data['username']}")
    
    # Chrome options - MINIMIZED for background operation (can restore to watch)
    chrome_options = Options()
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
    
    # Minimize window to taskbar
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
        
        # ========== ROBUST NAVIGATION TO VEHICLE FORM ==========
        # Use text-based navigation instead of fragile XPaths
        print("\n" + "="*60)
        print("NAVIGATING TO VEHICLE FORM")
        print("="*60)
        
        def click_menu_item(menu_text, submenu_text=None):
            """Click a menu or submenu item by its text content."""
            try:
                # Try multiple methods to find the menu item
                selectors = [
                    f"//a[contains(text(), '{menu_text}')]",
                    f"//span[contains(text(), '{menu_text}')]/parent::a",
                    f"//li[contains(., '{menu_text}')]/a",
                    f"//*[contains(@class, 'metismenu') or contains(@id, 'side-menu')]//a[contains(., '{menu_text}')]"
                ]
                
                for selector in selectors:
                    try:
                        element = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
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
                    driver.execute_script("arguments[0].click();", element)
                    print(f"  ✅ Clicked (link text): {menu_text}")
                    time.sleep(2)
                    return True
                except:
                    pass
                
                print(f"  ❌ Could not find: {menu_text}")
                return False
                
            except Exception as e:
                print(f"  ❌ Error clicking {menu_text}: {e}")
                return False
        
        # Step 1: Click on "Masters" menu
        print("Step 1: Opening Masters menu...")
        if not click_menu_item("Masters"):
            # Try looking for General Master directly
            print("  Trying to find General Master directly...")
        
        time.sleep(2)
        
        # Step 2: Click on "General Master" submenu  
        print("Step 2: Opening General Master...")
        if not click_menu_item("General Master"):
            print("  Could not find General Master, trying alternatives...")
            # Try clicking directly on a visible menu item
            try:
                general_masters = driver.find_elements(By.XPATH, "//a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'general')]")
                for gm in general_masters:
                    if gm.is_displayed():
                        driver.execute_script("arguments[0].click();", gm)
                        print("  ✅ Clicked General Master (alternative)")
                        break
            except:
                pass
        
        time.sleep(2)
        
        # Step 3: Click on "Vehicle" submenu
        print("Step 3: Opening Vehicle...")
        if not click_menu_item("Vehicle"):
            # Try direct URL navigation as fallback
            print("  Trying direct URL navigation to Vehicle...")
            try:
                current_url = driver.current_url
                base_url = current_url.split('/')[0] + '//' + current_url.split('/')[2]
                vehicle_urls = [
                    f"{base_url}/GeneralMaster/Vehicle",
                    f"{base_url}/Vehicle",
                    f"{base_url}/Masters/Vehicle"
                ]
                for url in vehicle_urls:
                    try:
                        driver.get(url)
                        time.sleep(3)
                        # Check if we reached the Vehicle page
                        if "vehicle" in driver.current_url.lower():
                            print(f"  ✅ Navigated directly to: {url}")
                            break
                    except:
                        continue
            except Exception as e:
                print(f"  ❌ Direct navigation failed: {e}")
        
        # Wait for Vehicle page to load fully
        time.sleep(5)
        
        # ========== FILL VEHICLE FORM FROM DATABASE ==========
        print("\n" + "="*60)
        print("FILLING VEHICLE FORM FROM DATABASE - EXTENDED VERSION")
        print("="*60)
        
        # Check for and switch to iframe if necessary
        print("Checking for iframes...")
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        print(f"Found {len(iframes)} iframe(s)")
        
        switched_to_iframe = False
        for i, iframe in enumerate(iframes):
            try:
                driver.switch_to.frame(iframe)
                # Check if VHL_REGNO2 exists in this iframe
                try:
                    test_element = driver.find_element(By.ID, "VHL_REGNO2")
                    print(f"✅ Found form elements in iframe {i}")
                    switched_to_iframe = True
                    break
                except:
                    driver.switch_to.default_content()
            except Exception as e:
                print(f"Could not switch to iframe {i}: {e}")
                driver.switch_to.default_content()
        
        if not switched_to_iframe:
            print("No iframe with form found, trying main content...")
        
        # Fetch vehicle data from database
        vehicle_data = get_vehicle_data()
        if vehicle_data:
            print(f"\n📋 Loaded vehicle data from database:")
            print(f"   Vehicle: {vehicle_data['vehicle_no_1']}-{vehicle_data['vehicle_no_2']}")
            print(f"   Load Type: {vehicle_data['load_type']}")
            print(f"   Owner: {vehicle_data['owner_name']}")
            
            # Wait for form to be fully loaded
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
                        print(f"  ✅ {field_name}: {value}")
                        return True
                    except:
                        pass
                    
                    # Try partial match
                    for option in select.options:
                        if value.upper() in option.text.upper():
                            select.select_by_visible_text(option.text)
                            print(f"  ✅ {field_name}: {option.text} (matched)")
                            return True
                    
                    print(f"  ⚠️ {field_name}: '{value}' not found in options")
                    return False
                except Exception as e:
                    print(f"  ❌ {field_name} failed: {e}")
                    return False
            
            # Helper function to fill text field
            def fill_text_field(element_id, value, field_name, use_tab=False):
                try:
                    field = driver.find_element(By.ID, element_id)
                    field.click()
                    time.sleep(0.2)
                    field.clear()
                    if use_tab:
                        field.send_keys(value)
                        field.send_keys(Keys.TAB)
                    else:
                        field.send_keys(value)
                    print(f"  ✅ {field_name}: {value}")
                    return True
                except Exception as e:
                    print(f"  ❌ {field_name} failed: {e}")
                    return False
            
            # Helper function to set date field
            def fill_date_field(element_id, value, field_name):
                try:
                    field = driver.find_element(By.ID, element_id)
                    field.click()
                    time.sleep(0.2)
                    field.clear()
                    field.send_keys(value)
                    field.send_keys(Keys.TAB)  # Tab to close date picker
                    print(f"  ✅ {field_name}: {value}")
                    return True
                except Exception as e:
                    print(f"  ❌ {field_name} failed: {e}")
                    return False
            
            print("\n--- Filling Form Fields ---")
            
            # 1. Vehicle No (Part 1) - VHL_REGNO2, press Tab for next field
            print("Filling Vehicle No...")
            try:
                field = driver.find_element(By.ID, 'VHL_REGNO2')
                field.click()
                time.sleep(0.3)
                field.clear()
                field.send_keys(vehicle_data['vehicle_no_1'])
                field.send_keys(Keys.TAB)  # Tab to next box
                time.sleep(0.3)
                
                # The second part should be automatically focused after Tab
                active_element = driver.switch_to.active_element
                active_element.send_keys(vehicle_data['vehicle_no_2'])
                print(f"  ✅ Vehicle No: {vehicle_data['vehicle_no_1']}-{vehicle_data['vehicle_no_2']}")
            except Exception as e:
                print(f"  ❌ Vehicle No failed: {e}")
            
            time.sleep(0.5)
            
            # 2. Load Type dropdown - VHL_LDT_CODE
            select_dropdown('VHL_LDT_CODE', vehicle_data['load_type'], 'Load Type')
            time.sleep(0.5)
            
            # 3. Registration Date - VHL_REGDATE
            fill_date_field('VHL_REGDATE', vehicle_data['registration_date'], 'Registration Date')
            time.sleep(0.5)
            
            # 4. Mfg. Year dropdown - VHL_MAKE
            select_dropdown('VHL_MAKE', vehicle_data['mfg_year'], 'Mfg. Year')
            time.sleep(0.5)
            
            # 5. Month dropdown - VHL_MONTH
            select_dropdown('VHL_MONTH', vehicle_data['month'], 'Month')
            time.sleep(0.5)
            
            # 6. Vehicle Type dropdown - VHL_VHLTYPE
            select_dropdown('VHL_VHLTYPE', vehicle_data['vehicle_type'], 'Vehicle Type')
            time.sleep(0.5)
            
            # 7. Ownership dropdown - VHL_OWNERSHIP
            select_dropdown('VHL_OWNERSHIP', vehicle_data['ownership'], 'Ownership')
            time.sleep(0.5)
            
            # 8. Model dropdown - VHL_VMOD_CODE
            select_dropdown('VHL_VMOD_CODE', vehicle_data['model'], 'Model')
            time.sleep(0.5)
            
            # 9. Owner Name - VHL_OWN_NAME
            fill_text_field('VHL_OWN_NAME', vehicle_data['owner_name'], 'Owner Name')
            time.sleep(0.5)
            
            # 10. RTO Type dropdown - VHL_RTOTYPE
            select_dropdown('VHL_RTOTYPE', vehicle_data['rto_type'], 'RTO Type')
            time.sleep(0.5)
            
            # 11. Valid Upto - VHL_REGVALIDITY
            fill_date_field('VHL_REGVALIDITY', vehicle_data['valid_upto'], 'Valid Upto')
            time.sleep(0.5)
            
            # 12. Current ODM - VHL_ODOMETER
            fill_text_field('VHL_ODOMETER', vehicle_data['current_odm'], 'Current ODM')
            time.sleep(0.5)
            
            # 13. Service Type dropdown - VHL_SERVICESTYPE
            select_dropdown('VHL_SERVICESTYPE', vehicle_data['service_type'], 'Service Type')
            time.sleep(0.5)
            
            # 14. Wheels - VHL_NOWHEELS
            fill_text_field('VHL_NOWHEELS', vehicle_data['wheels'], 'Wheels')
            time.sleep(0.5)
            
            print("\n" + "="*60)
            print("VEHICLE FORM FILLING COMPLETED!")
            print("="*60)
            
            # Mark vehicle as processed in database
            mark_vehicle_processed(vehicle_data['id'])
            
            # Switch back to default content if we were in an iframe
            if switched_to_iframe:
                driver.switch_to.default_content()
                print("Switched back to main content")
        else:
            print("❌ No unprocessed vehicle data found in database!")
            print("   Run vehicle_data_setup.py to add vehicle records.")
        
        print("\n✅ All operations completed successfully!")
        
    except Exception as e:
        print(f"❌ An error occurred: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close browser when user is done
        try:
            driver.quit()
            print("Browser closed.")
        except:
            pass


if __name__ == "__main__":
    print("="*60)
    print("KSS Roadways Automation - Database Integrated Version")
    print("Extended Vehicle Form Fields")
    print("="*60)
    run_automation()
