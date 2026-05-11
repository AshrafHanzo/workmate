"""
LinkedIn Resume Downloader - Profile Folder Session Version
-----------------------------------------------------------
1. Uses the 'linkedin_profile' folder to store/load your Login Session.
   - You MUST share the 'linkedin_profile' folder along with this script.
2. Downloads resumes to your local 'Downloads' folder.
"""

import os
import time
import shutil
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# --- CONFIG ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temp_downloads")
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_profile")
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

# URLs
POSTED_JOBS_URL = "https://www.linkedin.com/my-items/posted-jobs/"
LOGIN_URL = "https://www.linkedin.com/login"

# --- SELECTORS ---
APPLICANT_ITEM_SELECTOR = ".hiring-applicants__list-item"


def get_driver():
    """Sets up Chrome with the specific User Data Directory (Profile)."""
    if not os.path.exists(TEMP_DIR): os.makedirs(TEMP_DIR)
    
    # Ensure profile dir exists
    if not os.path.exists(PROFILE_DIR):
        print(f"[INFO] Creating new profile directory at: {PROFILE_DIR}")
        os.makedirs(PROFILE_DIR)

    chrome_options = Options()
    # IMPORTANT: This tells Chrome to use the specific folder for all settings/cookies
    chrome_options.add_argument(f"user-data-dir={PROFILE_DIR}")
    
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    
    prefs = {
        "download.default_directory": TEMP_DIR,
        "download.prompt_for_download": False,
        "plugins.always_open_pdf_externally": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    
    print("[INFO] Setting up Chrome Driver...")
    try:
        driver_path = ChromeDriverManager().install()
        # Path fix for Windows if needed
        if os.name == 'nt' and not driver_path.lower().endswith('.exe'):
             if os.path.isdir(driver_path):
                 driver_path = os.path.join(driver_path, "chromedriver.exe")
             elif os.path.isfile(driver_path):
                 driver_path = os.path.join(os.path.dirname(driver_path), "chromedriver.exe")
                 
        service = Service(driver_path)
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        print(f"[ERROR] Failed to setup driver: {e}")
        print("[TIP] Make sure no other Chrome windows are open using this profile!")
        raise e

def perform_manual_login_sequence():
    """resets session and waits for manual login"""
    print("\n" + "!"*60)
    print("       SESSION EXPIRED / NEW DEVICE -> RESETTING...")
    print("!"*60)
    
    # 1. Cleaning up old session
    if os.path.exists(PROFILE_DIR):
        print(f"[RESET] Removing old session files in {PROFILE_DIR}...")
        try:
            shutil.rmtree(PROFILE_DIR) # Force delete
            time.sleep(2)
        except Exception as e:
            print(f"[WARN] Could not fully remove profile (might be locked): {e}")

    # 2. Open Browser for Login
    print("[LOGIN] Opening browser for manual login...")
    driver = get_driver()
    driver.get(LOGIN_URL)
    
    print("\n*** PLEASE LOG IN MANUALLY IN THE BROWSER ***")
    print("waiting for Feed page...")
    
    while True:
        try:
            if "feed" in driver.current_url or "mynetwork" in driver.current_url:
                print("[SUCCESS] Login detected! Saving session...")
                break
        except: pass
        time.sleep(3)
        
    print("[INFO] Login successful. Closing browser to save session...")
    time.sleep(3)
    driver.quit()
    print("[DONE] Session Saved. Resuming automation...\n")
    time.sleep(2)

def check_login_status(driver):
    """Returns True if logged in, False otherwise."""
    try:
        driver.get("https://www.linkedin.com/feed/")
        time.sleep(5)
        if "login" in driver.current_url or "guest" in driver.current_url:
            return False
        return True
    except:
        return False

def scroll_sidebar(driver):
    print("     (Sidebar scrolling started...)")
    try:
        sidebar = None
        try: sidebar = driver.find_element(By.CSS_SELECTOR, ".hiring-applicants__list-container")
        except: 
            try: sidebar = driver.find_element(By.XPATH, "//*[contains(@class, 'hiring-applicants__list-container')]")
            except: pass
            
        if not sidebar:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            return

        last_count = 0
        for i in range(12): 
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", sidebar)
            time.sleep(1.5)
            items = driver.find_elements(By.CSS_SELECTOR, APPLICANT_ITEM_SELECTOR)
            if len(items) == last_count and i > 4: break
            last_count = len(items)
    except: pass

def process_current_page(driver, cat_name, target_dir):
    scroll_sidebar(driver)
    applicants = driver.find_elements(By.CSS_SELECTOR, APPLICANT_ITEM_SELECTOR)
    print(f"   [INFO] Found {len(applicants)} applicants on this page.")
    
    for i in range(len(applicants)):
        try:
            items = driver.find_elements(By.CSS_SELECTOR, APPLICANT_ITEM_SELECTOR)
            if i >= len(items): break
            item = items[i]
            driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", item)
            
            try: name = item.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__title, .hiring-applicants__list-item-name").text.strip()
            except: name = item.text.split('\n')[0].strip()
            if not name or "LinkedIn Member" in name: continue
            
            safe_name = "".join([c if c.isalnum() or c in " _-" else "_" for c in name]).replace(" ", "_").strip("_")
            try: item.click()
            except: driver.execute_script("arguments[0].click();", item)
            time.sleep(3) 

            dl_link = None
            candidates = driver.find_elements(By.XPATH, "//a | //button")
            for c in candidates:
                try:
                    if c.is_displayed():
                        txt = (c.text or "").lower()
                        lbl = (c.get_attribute("aria-label") or "").lower()
                        href = (c.get_attribute("href") or "").lower()
                        if "download" in txt or "download" in lbl or ("resume" in href and "download" in href):
                             dl_link = c
                             break
                except: pass
                
            if dl_link:
                target_name = f"{safe_name}.pdf"
                target_path = os.path.join(target_dir, target_name)
                if os.path.exists(target_path):
                    print(f"   [SKIP] Already exists: {name}")
                    continue
                
                for f in os.listdir(TEMP_DIR):
                    try: os.remove(os.path.join(TEMP_DIR, f))
                    except: pass
                    
                try: dl_link.click()
                except: driver.execute_script("arguments[0].click();", dl_link)
                
                for _ in range(20):
                    time.sleep(1)
                    files = [f for f in os.listdir(TEMP_DIR) if not f.endswith('.crdownload') and not f.endswith('.tmp')]
                    if files:
                        latest = max([os.path.join(TEMP_DIR, f) for f in files], key=os.path.getctime)
                        shutil.move(latest, target_path)
                        print(f"   [SAVED] {name} -> {target_path}")
                        break
            else:
                print(f"   [INFO] No resume found for {name}")
        except Exception as e:
            print(f"   [ERR] Error processing {i}: {e}")

def main():
    print(f"[INFO] Using Profile Folder: {PROFILE_DIR}")
    print(f"[INFO] Resumes will go to: {DOWNLOADS_DIR}")
    
    # 1. Initial Driver Setup
    driver = get_driver()
    
    # 2. Check Login
    if not check_login_status(driver):
        print("[WARN] Session Invalid/Expired.")
        driver.quit() # Close browser
        
        # 3. Perform Manual Login Sequence (Reset & Save)
        perform_manual_login_sequence()
        
        # 4. Restart Automation with NEW Session
        driver = get_driver()
        if not check_login_status(driver):
            print("[FATAL] Login failed even after manual sequence.")
            return
            
        # IMPORTANT: Navigate back to the starting point after login
        print("[INFO] Resuming... returning to Posted Jobs page.")
        driver.get(POSTED_JOBS_URL)
        time.sleep(5)

    try:
        print("[INFO] Session Valid. Starting Job Scan...")
        driver.get(POSTED_JOBS_URL)
        time.sleep(5)
        
        jobs_todo = []
        try:
            links = driver.find_elements(By.XPATH, "//a[contains(@href, '/hiring/jobs/')]")
            seen_urls = set()
            for l in links:
                href = l.get_attribute("href")
                if "/detail/" in href: base = href.split("/detail/")[0]
                elif "/applicants/" in href: base = href.split("/applicants/")[0]
                else: base = href
                if "hiring/jobs" in base and base not in seen_urls:
                    seen_urls.add(base)
                    try: title = l.text.split('\n')[0].strip()
                    except: title = "Unknown_Job"
                    if title: jobs_todo.append((title, base))
        except: pass
        
        if not jobs_todo:
            print("[WARN] No jobs found on 'Posted Jobs' page.")
        
        for job_title, job_url in jobs_todo:
            safe_title = "".join([c if c.isalnum() or c in " _-" else "_" for c in job_title]).replace(" ", "_").strip("_")
            job_folder = os.path.join(DOWNLOADS_DIR, safe_title)
            print(f"\nProcessing Job: {job_title}")
            
            cats = {"Unrated": "UNRATED", "Goodfit": "GOOD_FIT", "Maybe": "MAYBE"}
            for cat_name, cat_code in cats.items():
                print(f"  Category: {cat_name}")
                cat_folder = os.path.join(job_folder, cat_name)
                if not os.path.exists(cat_folder): os.makedirs(cat_folder)
                
                target_url = job_url
                if "applicants" not in target_url:
                    if target_url.endswith("/"): target_url += "applicants/"
                    else: target_url += "/applicants/"
                final_url = f"{target_url}?r={cat_code}"
                driver.get(final_url)
                time.sleep(5)
                process_current_page(driver, cat_name, cat_folder)
    finally:
        driver.quit()


# Module-level run function for automation loader
def run():
    """Entry point for automation loader"""
    main()
    return True


if __name__ == "__main__":
    main()
