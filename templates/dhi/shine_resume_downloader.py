"""
Shine.com Resume Downloader Automation
For DHI Consultancy

Downloads applicant resumes from Shine.com and organizes them by job name.
Uses the checkbox selection + Resume button + Download modal flow.
"""

import os
import json
import time
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains

# Configuration
SHINE_URL = "https://recruiter.shine.com"
JOBS_SHARED_URL = "https://recruiter.shine.com/myshine/jobs/shared"
USERNAME = "victaearlyjobstechno_1"
PASSWORD = "Early@2024"

# Download paths
DOWNLOADS_BASE = os.path.expanduser("~/Downloads/dhi_resumes")
TRACKER_FILE = os.path.join(DOWNLOADS_BASE, "downloaded_tracker.json")

# Ensure downloads folder exists
os.makedirs(DOWNLOADS_BASE, exist_ok=True)


class ShineResumeDownloader:
    def __init__(self):
        self.driver = None
        self.wait = None
        self.downloaded_tracker = self.load_tracker()
        self.main_window = None
        
    def load_tracker(self):
        """Load the tracker file"""
        if os.path.exists(TRACKER_FILE):
            with open(TRACKER_FILE, 'r') as f:
                return json.load(f)
        return {"jobs": {}, "last_run": None, "downloaded_candidates": []}
    
    def save_tracker(self):
        """Save the tracker file"""
        self.downloaded_tracker["last_run"] = datetime.now().isoformat()
        with open(TRACKER_FILE, 'w') as f:
            json.dump(self.downloaded_tracker, f, indent=2)
        print(f"[{self.timestamp()}] Tracker saved.")
    
    def timestamp(self):
        return datetime.now().strftime('%H:%M:%S')
    
    def setup_driver(self):
        """Setup Chrome driver with download preferences"""
        chrome_options = Options()
        
        prefs = {
            "download.default_directory": DOWNLOADS_BASE,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "plugins.always_open_pdf_externally": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 15)
        self.main_window = self.driver.current_window_handle
        print(f"[{self.timestamp()}] Chrome driver initialized")
        
    def login(self):
        """Login to Shine.com recruiter portal"""
        print(f"[{self.timestamp()}] Navigating to Shine.com...")
        self.driver.get(SHINE_URL)
        time.sleep(3)
        
        try:
            # Click on "Recruiter Login" button
            print(f"[{self.timestamp()}] Looking for Recruiter Login button...")
            try:
                recruiter_btn = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'Recruiter Login')]"))
                )
                recruiter_btn.click()
            except:
                # Try clicking login link directly
                login_link = self.driver.find_element(By.CSS_SELECTOR, "a[href*='login']")
                login_link.click()
            
            time.sleep(2)
            
            # Enter credentials
            print(f"[{self.timestamp()}] Entering credentials...")
            username_field = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input#name, input[name='username'], input[type='text']"))
            )
            username_field.clear()
            username_field.send_keys(USERNAME)
            
            password_field = self.driver.find_element(By.CSS_SELECTOR, "input#password, input[type='password']")
            password_field.clear()
            password_field.send_keys(PASSWORD)
            
            # Click login button
            login_btn = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit'], button.btn-secondary, input[type='submit']")
            login_btn.click()
            
            time.sleep(5)
            
            # Handle session reset if needed
            try:
                reset_link = self.driver.find_element(By.XPATH, "//*[contains(text(),'reset session')]")
                reset_link.click()
                time.sleep(3)
            except:
                pass
            
            print(f"[{self.timestamp()}] Login successful!")
            return True
            
        except Exception as e:
            print(f"[{self.timestamp()}] Login error: {e}")
            return False
    
    def navigate_to_jobs_shared(self):
        """Navigate to Jobs Shared page"""
        try:
            print(f"[{self.timestamp()}] Navigating to Jobs Shared...")
            
            # Click Jobs menu
            try:
                jobs_menu = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'Jobs')]"))
                )
                jobs_menu.click()
                time.sleep(1)
                
                # Click Manage Jobs
                manage_jobs = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'Manage Jobs')]"))
                )
                manage_jobs.click()
                time.sleep(2)
            except:
                self.driver.get(JOBS_SHARED_URL)
                time.sleep(3)
            
            # Click Jobs Shared tab
            try:
                jobs_shared_tab = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'Jobs Shared')]"))
                )
                jobs_shared_tab.click()
                time.sleep(2)
            except:
                pass
            
            print(f"[{self.timestamp()}] Jobs Shared page loaded!")
            return True
            
        except Exception as e:
            print(f"[{self.timestamp()}] Navigation error: {e}")
            return False
    
    def get_jobs(self):
        """Get list of all jobs with applicants"""
        jobs = []
        try:
            time.sleep(2)
            
            # Find all rows in the jobs table
            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr, .job-row")
            
            for row in rows:
                try:
                    # Find applicants link in this row
                    applicant_link = row.find_element(By.XPATH, ".//a[contains(text(),'Applicant')]")
                    applicants_text = applicant_link.text.strip()
                    
                    # Extract count
                    count_match = re.search(r'(\d+)', applicants_text)
                    if not count_match or int(count_match.group(1)) == 0:
                        continue
                    
                    applicant_count = int(count_match.group(1))
                    href = applicant_link.get_attribute("href")
                    
                    # Get job title
                    try:
                        job_title_elem = row.find_element(By.CSS_SELECTOR, "a[href*='job'], td:nth-child(2) a")
                        job_title = job_title_elem.text.strip()
                    except:
                        job_title = f"Job_{len(jobs)+1}"
                    
                    if job_title:
                        jobs.append({
                            "title": job_title,
                            "count": applicant_count,
                            "link": href
                        })
                        print(f"[{self.timestamp()}] Found: {job_title} - {applicant_count} applicants")
                        
                except (NoSuchElementException, StaleElementReferenceException):
                    continue
                    
        except Exception as e:
            print(f"[{self.timestamp()}] Error getting jobs: {e}")
            
        return jobs
    
    def sanitize_folder_name(self, name):
        """Convert job title to valid folder name"""
        name = re.sub(r'[<>:"/\\|?*]', '', name)
        name = name.replace(' ', '_')
        return name[:50]
    
    def create_job_folder(self, job_title):
        """Create folder for job resumes"""
        folder_name = self.sanitize_folder_name(job_title)
        folder_path = os.path.join(DOWNLOADS_BASE, folder_name)
        os.makedirs(folder_path, exist_ok=True)
        return folder_path
    
    def wait_for_download(self, folder, timeout=30):
        """Wait for download to complete"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            files = os.listdir(folder)
            # Check if any file is still downloading (.crdownload)
            downloading = [f for f in files if f.endswith('.crdownload')]
            if not downloading and files:
                time.sleep(1)  # Give a moment for file to finalize
                return True
            time.sleep(1)
        return False
    
    def download_resumes_for_job(self, job):
        """Download resumes for a specific job using checkbox + Resume button flow"""
        job_title = job["title"]
        job_folder = self.create_job_folder(job_title)
        
        print(f"\n{'='*60}")
        print(f"[{self.timestamp()}] Processing: {job_title}")
        print(f"[{self.timestamp()}] Folder: {job_folder}")
        print(f"{'='*60}")
        
        # Update Chrome download path for this job
        self.driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": job_folder
        })
        
        try:
            # Navigate to applicants page
            print(f"[{self.timestamp()}] Opening applicants page...")
            self.driver.get(job["link"])
            time.sleep(4)
            
            # Switch to new tab if opened
            if len(self.driver.window_handles) > 1:
                for handle in self.driver.window_handles:
                    if handle != self.main_window:
                        self.driver.switch_to.window(handle)
                        break
            
            time.sleep(2)
            
            downloaded_count = 0
            page_num = 1
            
            while True:
                print(f"\n[{self.timestamp()}] Processing page {page_num}...")
                
                # Find all candidate checkboxes
                checkboxes = self.driver.find_elements(By.CSS_SELECTOR, 
                    "input[type='checkbox'][name*='chkbox'], "
                    "input[type='checkbox'].candidate-checkbox, "
                    ".search-result-row input[type='checkbox'], "
                    "input[type='checkbox'][id*='chk']"
                )
                
                # Filter valid checkboxes (not header select-all)
                valid_checkboxes = []
                for cb in checkboxes:
                    try:
                        if cb.is_displayed() and cb.is_enabled():
                            # Skip select-all checkbox
                            parent = cb.find_element(By.XPATH, "./..")
                            if 'select-all' not in parent.get_attribute('class').lower():
                                valid_checkboxes.append(cb)
                    except:
                        continue
                
                print(f"[{self.timestamp()}] Found {len(valid_checkboxes)} candidates on this page")
                
                if not valid_checkboxes:
                    # Try alternate selector
                    valid_checkboxes = self.driver.find_elements(By.CSS_SELECTOR, 
                        "li input[type='checkbox'], "
                        "div.candidate input[type='checkbox']"
                    )
                    print(f"[{self.timestamp()}] Alternate search found {len(valid_checkboxes)} checkboxes")
                
                if valid_checkboxes:
                    # Select all candidates on this page
                    for cb in valid_checkboxes:
                        try:
                            if not cb.is_selected():
                                # Try clicking the checkbox
                                try:
                                    cb.click()
                                except:
                                    # Use JavaScript if direct click fails
                                    self.driver.execute_script("arguments[0].click();", cb)
                                time.sleep(0.3)
                        except:
                            continue
                    
                    time.sleep(1)
                    
                    # Click Resume download button in toolbar
                    print(f"[{self.timestamp()}] Clicking Resume button...")
                    try:
                        resume_btn = self.wait.until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, 
                                "a#id_a_res_dwn, "
                                "a[id*='res_dwn'], "
                                "a.cls_pop_exl_res_dwn, "
                                "a[title*='Resume'], "
                                "a[onclick*='resume']"
                            ))
                        )
                        resume_btn.click()
                    except:
                        # Try by text
                        resume_btn = self.driver.find_element(By.XPATH, "//a[contains(text(),'Resume')]")
                        resume_btn.click()
                    
                    time.sleep(2)
                    
                    # In the download modal, select "Download only selected results" and click Download
                    print(f"[{self.timestamp()}] Clicking Download in modal...")
                    try:
                        # Select the radio button for selected results
                        try:
                            selected_radio = self.driver.find_element(By.CSS_SELECTOR, 
                                "input[type='radio'][value*='selected'], "
                                "input#id_rad_sel_res"
                            )
                            if not selected_radio.is_selected():
                                selected_radio.click()
                        except:
                            pass
                        
                        time.sleep(1)
                        
                        # Click Download button in modal
                        download_btn = self.wait.until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, 
                                "input#id_but_res_dwn, "
                                "button#id_but_res_dwn, "
                                "input[value='Download'], "
                                "button.download-btn, "
                                ".modal button[type='submit']"
                            ))
                        )
                        download_btn.click()
                        
                        print(f"[{self.timestamp()}] Download initiated!")
                        
                        # Wait for download to complete
                        time.sleep(5)
                        
                        # Check if download started
                        files_before = set(os.listdir(job_folder))
                        self.wait_for_download(job_folder, timeout=60)
                        files_after = set(os.listdir(job_folder))
                        
                        new_files = files_after - files_before
                        if new_files:
                            print(f"[{self.timestamp()}] Downloaded: {new_files}")
                            downloaded_count += len(valid_checkboxes)
                        else:
                            print(f"[{self.timestamp()}] Waiting for download...")
                            time.sleep(10)
                        
                    except Exception as e:
                        print(f"[{self.timestamp()}] Modal interaction error: {e}")
                        # Take screenshot for debugging
                        self.driver.save_screenshot(os.path.join(job_folder, "download_error.png"))
                    
                    # Close modal if still open
                    try:
                        close_btn = self.driver.find_element(By.CSS_SELECTOR, ".modal .close, button.close, .modal-close")
                        close_btn.click()
                        time.sleep(1)
                    except:
                        pass
                
                # Check for next page
                try:
                    next_btn = self.driver.find_element(By.CSS_SELECTOR, 
                        "a.next, a[title='Next'], .pagination a:last-child, a[rel='next']"
                    )
                    if next_btn.is_enabled():
                        next_btn.click()
                        time.sleep(3)
                        page_num += 1
                    else:
                        break
                except:
                    break
            
            print(f"\n[{self.timestamp()}] Job '{job_title}' complete - Downloaded: {downloaded_count}")
            
            # Track this job as processed
            if job_title not in self.downloaded_tracker["jobs"]:
                self.downloaded_tracker["jobs"][job_title] = {
                    "last_downloaded": datetime.now().isoformat(),
                    "count": downloaded_count
                }
            
            # Close extra tabs
            if len(self.driver.window_handles) > 1:
                for handle in self.driver.window_handles:
                    if handle != self.main_window:
                        self.driver.switch_to.window(handle)
                        self.driver.close()
                self.driver.switch_to.window(self.main_window)
            
            return downloaded_count
            
        except Exception as e:
            print(f"[{self.timestamp()}] Error processing job: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def run(self):
        """Main execution flow"""
        print("\n" + "=" * 60)
        print("SHINE.COM RESUME DOWNLOADER")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Download path: {DOWNLOADS_BASE}")
        print("=" * 60 + "\n")
        
        total_downloaded = 0
        
        try:
            self.setup_driver()
            
            if not self.login():
                print("Login failed! Exiting...")
                return
            
            if not self.navigate_to_jobs_shared():
                print("Failed to navigate to jobs! Exiting...")
                return
            
            jobs = self.get_jobs()
            print(f"\n[{self.timestamp()}] Found {len(jobs)} jobs with applicants")
            
            if not jobs:
                print("[WARNING] No jobs found. Taking debug screenshot...")
                self.driver.save_screenshot(os.path.join(DOWNLOADS_BASE, "debug_no_jobs.png"))
                
                # Try direct URL
                print("[INFO] Trying direct Jobs Shared URL...")
                self.driver.get(JOBS_SHARED_URL)
                time.sleep(3)
                jobs = self.get_jobs()
            
            for job in jobs:
                count = self.download_resumes_for_job(job)
                total_downloaded += count
                self.save_tracker()
            
            print("\n" + "=" * 60)
            print("DOWNLOAD COMPLETE!")
            print(f"Total resumes downloaded: {total_downloaded}")
            print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 60 + "\n")
            
        except Exception as e:
            print(f"[ERROR] {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.save_tracker()
            input("\nPress Enter to close browser...")
            if self.driver:
                self.driver.quit()


if __name__ == "__main__":
    downloader = ShineResumeDownloader()
    downloader.run()
