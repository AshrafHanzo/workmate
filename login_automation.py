"""
Selenium Automation Script for KSS Roadways Login
This script automates the login process for https://kssroadwaystest.lozics.com/
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time


def login_to_kss_roadways():
    """
    Automates login to KSS Roadways website
    """
    # Login credentials
    email = "ashraf.ali@workboosterai.com"
    password = "Welcome@123"
    
    # Website URL
    url = "https://kssroadwaystest.lozics.com/"
    
    # XPaths for form elements
    email_xpath = '//*[@id="UserName"]'
    password_xpath = '//*[@id="Password"]'
    
    # Chrome options
    chrome_options = Options()
    # Uncomment the line below to run in headless mode (no browser window)
    # chrome_options.add_argument("--headless")
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-popup-blocking")
    
    # Initialize WebDriver
    print("Initializing Chrome WebDriver...")
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )
    
    try:
        # Navigate to the website
        print(f"Navigating to {url}...")
        driver.get(url)
        
        # Wait for the page to load
        wait = WebDriverWait(driver, 10)
        
        # Wait for email field and fill it
        print("Waiting for email field...")
        email_field = wait.until(
            EC.presence_of_element_located((By.XPATH, email_xpath))
        )
        email_field.clear()
        email_field.send_keys(email)
        print(f"Email entered: {email}")
        
        # Find password field and fill it
        print("Filling password field...")
        password_field = driver.find_element(By.XPATH, password_xpath)
        password_field.clear()
        password_field.send_keys(password)
        print("Password entered successfully")
        
        # Click the Sign In button
        print("Clicking Sign In button...")
        sign_in_button_xpath = '//*[@id="btnSubmit"]'
        sign_in_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, sign_in_button_xpath))
        )
        sign_in_button.click()
        print("Sign In button clicked!")
        
        # Wait for page to load after login
        time.sleep(5)
        
        # Click Submit button after login (if another submit appears)
        print("Looking for Submit button after login...")
        try:
            submit_after_login_xpath = '//*[@id="btnSubmit"]'
            submit_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, submit_after_login_xpath))
            )
            submit_button.click()
            print("Submit button clicked!")
            time.sleep(3)
        except Exception as e:
            print(f"No additional submit button found or already submitted: {e}")
        
        # Wait for page transition
        time.sleep(3)
        
        # Navigate to Masters section on dashboard
        print("Navigating to Masters...")
        masters_xpath = '/html/body/div[1]/div[9]/div/section/div/a[1]'
        masters_found = False
        
        # Strategy 1: Try the provided XPath
        try:
            masters_link = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, masters_xpath))
            )
            driver.execute_script("arguments[0].click();", masters_link)
            masters_found = True
            print("Masters section opened (XPath method)!")
        except Exception as e:
            print(f"XPath method failed: {e}")
        
        # Strategy 2: Find by link text or partial link text
        if not masters_found:
            try:
                masters_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, "Masters"))
                )
                driver.execute_script("arguments[0].click();", masters_link)
                masters_found = True
                print("Masters section opened (link text method)!")
            except Exception as e:
                print(f"Link text method failed: {e}")
        
        # Strategy 3: Find by text content using XPath
        if not masters_found:
            try:
                masters_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'Masters')]"))
                )
                driver.execute_script("arguments[0].click();", masters_link)
                masters_found = True
                print("Masters section opened (text content method)!")
            except Exception as e:
                print(f"Text content method failed: {e}")
        
        # Strategy 4: Find parent anchor of Masters text
        if not masters_found:
            try:
                masters_link = driver.find_element(By.XPATH, "//span[contains(text(), 'Masters')]/ancestor::a")
                driver.execute_script("arguments[0].click();", masters_link)
                masters_found = True
                print("Masters section opened (ancestor method)!")
            except Exception as e:
                print(f"Ancestor method failed: {e}")
        
        # Strategy 5: Click on a clickable parent div containing Masters
        if not masters_found:
            try:
                masters_link = driver.find_element(By.XPATH, "//span[contains(text(), 'Masters')]/..")
                driver.execute_script("arguments[0].click();", masters_link)
                masters_found = True
                print("Masters section opened (parent div method)!")
            except Exception as e:
                print(f"Parent div method failed: {e}")
        
        if not masters_found:
            raise Exception("Could not find Masters element using any method")
        
        # Wait for Masters page to load
        time.sleep(3)
        
        # Click on "General Master" in the side menu
        print("Opening General Master...")
        general_master_found = False
        
        # Strategy 1: Try the provided XPath for side-menu li[3]
        try:
            side_menu_xpath = '//*[@id="side-menu"]/li[3]/a'
            general_master = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, side_menu_xpath))
            )
            driver.execute_script("arguments[0].click();", general_master)
            general_master_found = True
            print("General Master opened (XPath li[3] method)!")
        except Exception as e:
            print(f"XPath li[3] method failed: {e}")
        
        # Strategy 2: Find by link text
        if not general_master_found:
            try:
                general_master = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.LINK_TEXT, "General Master"))
                )
                driver.execute_script("arguments[0].click();", general_master)
                general_master_found = True
                print("General Master opened (link text method)!")
            except Exception as e:
                print(f"Link text method failed: {e}")
        
        # Strategy 3: Find by partial link text
        if not general_master_found:
            try:
                general_master = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, "General"))
                )
                driver.execute_script("arguments[0].click();", general_master)
                general_master_found = True
                print("General Master opened (partial link text method)!")
            except Exception as e:
                print(f"Partial link text method failed: {e}")
        
        # Strategy 4: Find by XPath text contains
        if not general_master_found:
            try:
                general_master = driver.find_element(By.XPATH, "//a[contains(text(), 'General Master')]")
                driver.execute_script("arguments[0].click();", general_master)
                general_master_found = True
                print("General Master opened (XPath text method)!")
            except Exception as e:
                print(f"XPath text method failed: {e}")
        
        if not general_master_found:
            raise Exception("Could not find General Master element")
        
        # Wait for submenu to expand
        time.sleep(2)
        
        # Click on Vehicle option
        print("Opening Vehicle...")
        vehicle_found = False
        
        # Strategy 1: Try the provided XPath for Vehicle
        try:
            vehicle_xpath = '//*[@id="side-menu"]/li[3]/ul/li/a'
            vehicle_link = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, vehicle_xpath))
            )
            driver.execute_script("arguments[0].click();", vehicle_link)
            vehicle_found = True
            print("Vehicle page opened (XPath method)!")
        except Exception as e:
            print(f"Vehicle XPath method failed: {e}")
        
        # Strategy 2: Find by link text
        if not vehicle_found:
            try:
                vehicle_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.LINK_TEXT, "Vehicle"))
                )
                driver.execute_script("arguments[0].click();", vehicle_link)
                vehicle_found = True
                print("Vehicle page opened (link text method)!")
            except Exception as e:
                print(f"Vehicle link text method failed: {e}")
        
        # Strategy 3: Find by XPath text contains
        if not vehicle_found:
            try:
                vehicle_link = driver.find_element(By.XPATH, "//a[contains(text(), 'Vehicle')]")
                driver.execute_script("arguments[0].click();", vehicle_link)
                vehicle_found = True
                print("Vehicle page opened (XPath text method)!")
            except Exception as e:
                print(f"Vehicle XPath text method failed: {e}")
        
        if not vehicle_found:
            raise Exception("Could not find Vehicle element")
        
        # Wait to see the result
        print("\n✅ All navigation completed successfully!")
        print("Waiting 10 seconds for you to see the result...")
        time.sleep(10)
        
    except Exception as e:
        print(f"❌ An error occurred: {e}")
        
    finally:
        # Close the browser
        print("Closing browser...")
        driver.quit()
        print("Browser closed.")


if __name__ == "__main__":
    login_to_kss_roadways()
