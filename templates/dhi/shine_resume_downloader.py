"""
Shine.com Resume Downloader Automation
For DHI Consultancy

Downloads applicant resumes from Shine.com using:
1. Navigate to Jobs Shared
2. Click on Applicants link
3. Skip any popup that appears
4. Select candidates with checkboxes
5. Click Resume button to download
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
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Configuration
SHINE_URL = "https://recruiter.shine.com"
JOBS_SHARED_URL = "https://recruiter.shine.com/myshine/jobs/shared"
USERNAME = "victaearlyjobstechno_1"
PASSWORD = "Early@2024"

# Download paths
DOWNLOADS_BASE = os.path.expanduser("~/Downloads/dhi_resumes")
TRACKER_FILE = os.path.join(DOWNLOADS_BASE, "downloaded_tracker.json")

# Ensure folder exists
os.makedirs(DOWNLOADS_BASE, exist_ok=True)


class ShineResumeDownloader:
    def __init__(self):
        self.driver = None
        self.wait = None
        self.downloaded_tracker = self.load_tracker()
        
    def load_tracker(self):
        if os.path.exists(TRACKER_FILE):
            try:
                with open(TRACKER_FILE, 'r') as f:
                    content = f.read().strip()
                    if not content:
                        return {"jobs": {}, "last_run": None}
                    return json.loads(content)
            except (json.JSONDecodeError, Exception) as e:
                print(f"[{self.ts()}] Warning: Tracker file corrupt or empty, resetting: {e}")
                return {"jobs": {}, "last_run": None}
        return {"jobs": {}, "last_run": None}
    
    def save_tracker(self):
        self.downloaded_tracker["last_run"] = datetime.now().isoformat()
        with open(TRACKER_FILE, 'w') as f:
            json.dump(self.downloaded_tracker, f, indent=2)
        print(f"[{self.ts()}] Tracker saved.")
    
    def ts(self):
        return datetime.now().strftime('%H:%M:%S')
    
    def setup_driver(self, job_folder=None):
        """Setup Chrome driver with download path"""
        chrome_options = Options()
        
        download_path = job_folder if job_folder else DOWNLOADS_BASE
        
        prefs = {
            "download.default_directory": download_path,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "plugins.always_open_pdf_externally": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_argument("--disable-popup-blocking")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 20)
        print(f"[{self.ts()}] Chrome driver initialized")
    
    def login(self):
        """Login to Shine.com"""
        print(f"[{self.ts()}] Opening Shine.com...")
        self.driver.get(SHINE_URL)
        time.sleep(3)
        
        try:
            # Click Recruiter Login
            try:
                recruiter_btn = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(),'Recruiter Login')]"))
                )
                recruiter_btn.click()
                time.sleep(2)
            except:
                pass
            
            # Enter credentials
            print(f"[{self.ts()}] Entering credentials...")
            try:
                username_field = self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input#name"))
                )
                username_field.clear()
                username_field.send_keys(USERNAME)
                
                password_field = self.driver.find_element(By.CSS_SELECTOR, "input#password")
                password_field.clear()
                password_field.send_keys(PASSWORD)
                
                login_btn = self.driver.find_element(By.CSS_SELECTOR, "button.btn-secondary")
                login_btn.click()
                time.sleep(5)
            except Exception as e:
                print(f"[{self.ts()}] Login form: {e}")
            
            # Handle session reset
            try:
                reset_link = self.driver.find_element(By.XPATH, "//*[contains(text(),'reset session')]")
                reset_link.click()
                time.sleep(3)
            except:
                pass
            
            print(f"[{self.ts()}] Login successful!")
            return True
            
        except Exception as e:
            print(f"[{self.ts()}] Login error: {e}")
            return False
    
    def navigate_to_jobs_shared(self):
        """Navigate to Jobs Shared page"""
        print(f"[{self.ts()}] Navigating to Jobs Shared...")
        
        self.driver.get(JOBS_SHARED_URL)
        time.sleep(4)
        
        # Click Jobs Shared tab
        try:
            jobs_shared_tab = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//a[text()='Jobs Shared']"))
            )
            jobs_shared_tab.click()
            time.sleep(3)
            print(f"[{self.ts()}] Clicked Jobs Shared tab")
        except:
            pass
        
        print(f"[{self.ts()}] Jobs Shared page loaded")
        return True
    
    def get_jobs(self):
        """Get list of jobs with applicants"""
        jobs = []
        time.sleep(2)
        
        # Find all job rows/items
        # Based on inspection: Structure is UL > LI. Each LI has a checkbox with the Job ID.
        try:
            # We look for the checkboxes that have values (Job IDs)
            # Exclude the "select all" header checkbox if it exists
            job_checkboxes = self.driver.find_elements(By.CSS_SELECTOR, "li input[type='checkbox']")
            print(f"[{self.ts()}] Found {len(job_checkboxes)} job rows (checkboxes)")
            
            for cb in job_checkboxes:
                try:
                    job_id = cb.get_attribute("value")
                    if not job_id or not job_id.isdigit():
                        continue
                        
                    # Find the parent LI row
                    row = cb.find_element(By.XPATH, "./ancestor::li")
                    
                    # 1. Get Job Title
                    try:
                        title_elem = row.find_element(By.CLASS_NAME, "cls_jobTitle")
                        job_title = title_elem.text.strip()
                    except:
                        job_title = f"Job_{job_id}"
                    
                    # 2. Get Applicant Count & Link
                    # The link text is like "144 Applicants"
                    try:
                        app_link = row.find_element(By.XPATH, ".//a[contains(text(), 'Applicant')]")
                        app_text = app_link.text.strip()
                        
                        count_match = re.search(r'(\d+)', app_text)
                        if not count_match:
                            continue
                            
                        count = int(count_match.group(1))
                        if count == 0:
                            continue
                            
                    except:
                        # If no applicant link found in this row, skip
                        continue
                    
                    jobs.append({
                        "id": job_id,
                        "title": job_title,
                        "count": count
                    })
                    print(f"[{self.ts()}] ✓ Found: {job_title} (ID: {job_id}) - {count} applicants")
                    
                except Exception as e:
                    print(f"[{self.ts()}] Error parsing row: {e}")
                    continue
                    
        except Exception as e:
            print(f"[{self.ts()}] Error getting jobs: {e}")
            import traceback
            traceback.print_exc()

        return jobs
    
    def sanitize_name(self, name):
        """Clean name for folder/file"""
        name = re.sub(r'[<>:"/\\|?*]', '', name)
        name = name.replace(' ', '_')
        return name[:50]
    
    def create_job_folder(self, job_title):
        """Create folder for job resumes"""
        folder_name = self.sanitize_name(job_title)
        folder_path = os.path.join(DOWNLOADS_BASE, folder_name)
        folder_path = os.path.normpath(folder_path)  # Fix mixed slashes
        os.makedirs(folder_path, exist_ok=True)
        return folder_path
    
    def get_candidate_name(self, row):
        """Robust name extraction helper"""
        name = "Unknown"
        try:
            # Prioritize specific name selectors
            name_selectors = [
                ".cls_candidate_details strong",  # Key selector for detailed view
                "a.cls_candidate_name", 
                ".cls_candidate_name",
                ".candidate_name",
                "div.cls_candidate_name",
                "span.cls_candidate_name",
                "a[id^='id_a_cand_name']"
            ]
            for selector in name_selectors:
                try:
                    name_el = row.find_element(By.CSS_SELECTOR, selector)
                    name_text = name_el.text.strip()
                    if name_text:
                        name = name_text
                        break
                except: continue
            
            # Final fallback: extract from raw text
            if name == "Unknown":
                row_text = row.text.split('\n')[0].strip()
                if row_text and len(row_text) < 50:
                    name = row_text
        except: pass
        return name

    def handle_popup(self, max_attempts=3):
        """Handle any popup that appears - click Skip and verify closure"""
        for attempt in range(max_attempts):
            try:
                # 1. Force hide Coach Overlay and Tooltips via JS (Very effective for persistent overlays)
                coach_js = """
                var elements = document.querySelectorAll('#coachOverlay, #coachTooltip1, .coach-tooltip-overlay, .coach-tooltip');
                for (var i = 0; i < elements.length; i++) {
                    elements[i].style.display = 'none';
                    elements[i].style.visibility = 'hidden';
                    elements[i].style.opacity = '0';
                    elements[i].style.pointerEvents = 'none';
                }
                """
                try:
                    self.driver.execute_script(coach_js)
                except: pass
                
                # 2. Try to find and click Skip button (Prioritize #skip1 from inspection)
                skip_selectors = [
                    "button#skip1", 
                    "//button[text()='Skip']",
                    "//button[contains(text(),'Skip')]",
                    "//a[text()='Skip']",
                    "//span[text()='Skip']",
                    "//button[contains(@class,'skip')]"
                ]
                
                clicked = False
                for selector in skip_selectors:
                    try:
                        if selector.startswith("//"):
                            skip_btns = self.driver.find_elements(By.XPATH, selector)
                        else:
                            skip_btns = self.driver.find_elements(By.CSS_SELECTOR, selector)
                            
                        for skip_btn in skip_btns:
                            if skip_btn.is_displayed():
                                skip_btn.click()
                                print(f"[{self.ts()}] Attempt {attempt+1}: Clicked Skip button")
                                clicked = True
                                time.sleep(2)
                                break
                        if clicked: break
                    except:
                        continue
                
                # Check for other blocking modals
                try:
                    close_btns = self.driver.find_elements(By.CSS_SELECTOR, ".modal .close, button.close, .ui-dialog-titlebar-close")
                    for btn in close_btns:
                        if btn.is_displayed():
                            btn.click()
                            print(f"[{self.ts()}] Closed modal/dialog")
                            clicked = True
                except: pass

                # Verification
                time.sleep(1)
                popup_visible = False
                for selector in skip_selectors:
                    try:
                        if selector.startswith("//"):
                            btns = self.driver.find_elements(By.XPATH, selector)
                        else:
                            btns = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for btn in btns:
                            if btn.is_displayed():
                                popup_visible = True
                                break
                        if popup_visible: break
                    except:
                        continue
                
                if not popup_visible:
                    if clicked or attempt > 0:
                        print(f"[{self.ts()}] View confirmed clear.")
                    return True
                
                print(f"[{self.ts()}] Blockers still visible, retrying...")
                time.sleep(1)
                        
            except Exception as e:
                print(f"[{self.ts()}] handle_popup error: {e}")
        
        return False

    def ensure_session(self):
        """Check if session is valid, if not re-login"""
        try:
            # Simple check to see if driver is alive
            _ = self.driver.title
            return True
        except Exception:
            print(f"[{self.ts()}] Session lost! Re-initializing...")
            try:
                if self.driver:
                    self.driver.quit()
            except: pass
            
            self.setup_driver()
            if self.login():
                return True
            return False
    
    def select_all_candidates(self):
        """Select all candidates on the current page"""
        selected = 0
        
        try:
            # Find all candidate checkboxes
            checkboxes = self.driver.find_elements(By.CSS_SELECTOR, 
                "input[type='checkbox']")
            
            for cb in checkboxes:
                try:
                    # Skip if it's a header/select-all checkbox
                    parent_class = cb.find_element(By.XPATH, "./..").get_attribute("class") or ""
                    if "header" in parent_class.lower() or "all" in (cb.get_attribute("id") or "").lower():
                        continue
                    
                    if cb.is_displayed() and not cb.is_selected():
                        try:
                            cb.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", cb)
                        selected += 1
                        time.sleep(0.2)
                except:
                    continue
            
            print(f"[{self.ts()}] Selected {selected} candidates")
            
        except Exception as e:
            print(f"[{self.ts()}] Select error: {e}")
        
        return selected
    
    def click_resume_download(self, job_folder):
        """Click the Resume button to download"""
        try:
            # Set download path for this job
            self.driver.execute_cdp_cmd("Page.setDownloadBehavior", {
                "behavior": "allow",
                "downloadPath": job_folder
            })
            
            # Find and click Resume button
            resume_selectors = [
                "a#id_a_res_dwn",
                "a[id*='res_dwn']",
                "a.cls_pop_exl_res_dwn",
                "//a[contains(text(),'Resume')]",
                "//a[@title='Resume']"
            ]
            
            for selector in resume_selectors:
                try:
                    if selector.startswith("//"):
                        resume_btn = self.driver.find_element(By.XPATH, selector)
                    else:
                        resume_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if resume_btn.is_displayed():
                        resume_btn.click()
                        print(f"[{self.ts()}] Clicked Resume button")
                        time.sleep(2)
                        break
                except:
                    continue
            
            # Handle download modal - click Download button
            download_selectors = [
                "input#id_but_res_dwn",
                "button#id_but_res_dwn",
                "input[value='Download']",
                "button[value='Download']",
                "//input[@value='Download']",
                "//button[text()='Download']"
            ]
            
            for selector in download_selectors:
                try:
                    if selector.startswith("//"):
                        download_btn = self.driver.find_element(By.XPATH, selector)
                    else:
                        download_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    
                    if download_btn.is_displayed():
                        download_btn.click()
                        print(f"[{self.ts()}] Clicked Download button")
                        time.sleep(5)  # Wait for download
                        return True
                except:
                    continue
            
        except Exception as e:
            print(f"[{self.ts()}] Download error: {e}")
        
        return False
    
    def wait_for_downloads(self, folder, timeout=60):
        """Wait for downloads to complete"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            files = os.listdir(folder)
            downloading = [f for f in files if f.endswith('.crdownload') or f.endswith('.tmp')]
            if not downloading:
                return True
            time.sleep(2)
        return False
    
    def process_job(self, job):
        """Process all applicants for a job"""
        # 1. Ensure driver session is active
        if not self.ensure_session():
            print(f"[{self.ts()}] Failed to recover session. Skipping job.")
            return 0

        job_title = job["title"]
        job_id = job["id"]
        job_folder = self.create_job_folder(job_title)
        
        print(f"\n{'='*60}")
        print(f"[{self.ts()}] Processing: {job_title}")
        print(f"[{self.ts()}] ID: {job_id}")
        print(f"[{self.ts()}] Folder: {job_folder}")
        print(f"{'='*60}")
        
        jobs_shared_url = JOBS_SHARED_URL
        downloaded_pages = 0
        
        # Load already downloaded candidates for this job
        job_tracker = self.downloaded_tracker.setdefault("jobs", {}).setdefault(job_title, {})
        downloaded_candidates = set(job_tracker.get("candidates", []))
        print(f"[{self.ts()}] Already downloaded candidates: {len(downloaded_candidates)}")
        
        try:
            # 2. STRICT TAB CLEANUP: Close all tabs except the main one
            main_handle = self.driver.window_handles[0]
            if len(self.driver.window_handles) > 1:
                print(f"[{self.ts()}] Cleaning up {len(self.driver.window_handles)-1} old tabs...")
                for handle in self.driver.window_handles[1:]:
                    self.driver.switch_to.window(handle)
                    self.driver.close()
                self.driver.switch_to.window(main_handle)

            # Force navigation to Jobs Shared page to ensure we are at the root
            print(f"[{self.ts()}] Navigating to Jobs Shared root...")
            self.driver.get(jobs_shared_url)
            time.sleep(4)
            
            # Find the row with this Job ID
            print(f"[{self.ts()}] Finding job row for ID: {job_id}...")
            try:
                # Wait for the specific job checkbox to appear
                checkbox_selector = f"input[type='checkbox'][value='{job_id}']"
                checkbox = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, checkbox_selector)))
                row = checkbox.find_element(By.XPATH, "./ancestor::li")
                
                # Find Applicant link in this row and Click it
                app_link = row.find_element(By.XPATH, ".//a[contains(text(), 'Applicant')]")
                print(f"[{self.ts()}] Clicking Applicants link for: {job_title}")
                
                # Store handles before click
                handles_before = self.driver.window_handles
                app_link.click()
                time.sleep(8)  # Wait for new tab/page load
                
                # Switch to new window ONLY if a new handle appeared
                handles_after = self.driver.window_handles
                if len(handles_after) > len(handles_before):
                    new_handle = [h for h in handles_after if h not in handles_before][0]
                    self.driver.switch_to.window(new_handle)
                    print(f"[{self.ts()}] Switched to new applicant tab")
                
            except Exception as e:
                print(f"[{self.ts()}] Could not find job row or click link: {e}")
                return 0
            
            # Switch to new window if opened
            if len(self.driver.window_handles) > 1:
                self.driver.switch_to.window(self.driver.window_handles[-1])

            # Handle any popup (click Skip and verify)
            print(f"[{self.ts()}] Checking for popups...")
            if not self.handle_popup(max_attempts=5):
                print(f"[{self.ts()}] Warning: Popup might still be blocking the view.")
            
            page_num = 1
            
            # 3. LOAD TEXT LOG (Candidate Names)
            log_file = os.path.join(job_folder, "downloaded_candidates.txt")
            already_logged_names = []
            if os.path.exists(log_file):
                with open(log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if "|" in line:
                            already_logged_names.append(line.split("|")[0].strip().lower())
            
            last_page_names = set() # For name-based page-stuck detection
            
            while True:
                print(f"\n[{self.ts()}] Processing page {page_num}...")
                
                try:
                    # Find and Extract NAMES of all candidates on this page first
                    candidate_rows = self.driver.find_elements(By.CSS_SELECTOR, "div.cls_loop_chng")
                    
                    # Capture first row for STALENESS check later
                    first_row_elem = candidate_rows[0] if candidate_rows else None
                    
                    current_page_names = []
                    
                    for row_el in candidate_rows:
                        try:
                            row_name = self.get_candidate_name(row_el)
                            if row_name != "Unknown":
                                current_page_names.append(row_name.lower())
                        except: pass
                    
                    # 5. NAME-BASED PAGE-STUCK DETECTION
                    current_names_set = set(current_page_names)
                    
                    if current_names_set and current_names_set == last_page_names:
                        print(f"[{self.ts()}] Page names identical to previous. Retrying verification in 5s...")
                        time.sleep(5)
                        
                        # Re-scrape to be sure
                        candidate_rows = self.driver.find_elements(By.CSS_SELECTOR, "div.cls_loop_chng")
                        retry_names = []
                        for row_el in candidate_rows:
                            try:
                                r_name = self.get_candidate_name(row_el)
                                if r_name != "Unknown":
                                    retry_names.append(r_name.lower())
                            except: pass
                        
                        current_names_set = set(retry_names)
                        if current_names_set and current_names_set == last_page_names:
                            print(f"[{self.ts()}] Page content CONFIRMED identical.")
                            print(f"   Previous: {list(last_page_names)[:3]}...")
                            print(f"   Current:  {list(current_names_set)[:3]}...")
                            break
                            
                    last_page_names = current_names_set

                    print(f"[{self.ts()}] Found {len(candidate_rows)} candidates on page")
                    
                    for i in range(len(candidate_rows)):
                        # Re-find rows to avoid stale element exceptions
                        rows = self.driver.find_elements(By.CSS_SELECTOR, "div.cls_loop_chng")
                        if i >= len(rows): break
                        
                        row = rows[i]
                        
                        try:
                            # Scroll row into view
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", row)
                            time.sleep(1)
                            
                            # Get Checkbox and ID
                            checkbox = row.find_element(By.CSS_SELECTOR, "input.cls_checkbox")
                            candidate_id = checkbox.get_attribute("value")
                            
                            # Find Name (Use Helper)
                            name = self.get_candidate_name(row)
                            
                            # 4. STRICT NAME-BASED DEDUPLICATION
                            if name.lower() in already_logged_names:
                                print(f"[{self.ts()}] Skip: {name} - Already in log")
                                if checkbox.is_selected():
                                    try: checkbox.click()
                                    except: self.driver.execute_script("arguments[0].click();", checkbox)
                                continue
                            
                            # Check visual indicator (Excel Downloaded)
                            try:
                                visual_text = row.text.lower()
                                if "excel downloaded" in visual_text or "resume downloaded" in visual_text:
                                    print(f"[{self.ts()}] Skip: {name} - Website says downloaded")
                                    # LOG as SKIPPED_VISUAL
                                    with open(log_file, "a", encoding="utf-8") as f:
                                        f.write(f"{name} | {candidate_id} | SKIPPED_VISUAL | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                                    already_logged_names.append(name.lower())
                                        
                                    if checkbox.is_selected():
                                        try: checkbox.click()
                                        except: self.driver.execute_script("arguments[0].click();", checkbox)
                                    continue
                            except: pass
                                
                            print(f"[{self.ts()}] New Candidate: {name} ({candidate_id})")
                            
                            # count files before
                            files_before = set(os.listdir(job_folder)) if os.path.exists(job_folder) else set()

                            # 1. Select Checkbox
                            if not checkbox.is_selected():
                                try: checkbox.click()
                                except: self.driver.execute_script("arguments[0].click();", checkbox)
                                time.sleep(1)
                            
                            # 2. SET DOWNLOAD PATH (CRITICAL FOR ONE-BY-ONE)
                            try:
                                self.driver.execute_cdp_cmd("Page.setDownloadBehavior", {
                                    "behavior": "allow",
                                    "downloadPath": job_folder
                                })
                            except: pass

                            # 3. Click Resume Button (Toolbar)
                            resume_btn = self.driver.find_element(By.ID, "id_a_res_dwn")
                            resume_btn.click()
                            time.sleep(2)
                            
                            # 4. Click Download Button (Modal)
                            download_btn = self.driver.find_element(By.ID, "id_but_res_dwn")
                            download_btn.click()
                            
                            # 4. Wait for download
                            self.wait_for_downloads(job_folder, timeout=15)
                            
                            # Check if file arrived
                            files_after = set(os.listdir(job_folder))
                            new_files = files_after - files_before
                            if new_files:
                                print(f"[{self.ts()}] ✓ Downloaded: {new_files}")
                                # Add to tracker and TEXT LOG
                                job_tracker.setdefault("candidates", []).append(candidate_id)
                                downloaded_candidates.add(candidate_id)
                                
                                with open(log_file, "a", encoding="utf-8") as f:
                                    f.write(f"{name} | {candidate_id} | DOWNLOADED | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                                already_logged_names.append(name.lower())
                                
                                print(f"[{self.ts()}] ✓ Logged: {name}")
                                downloaded_pages += 1 # Count candidates effectively
                            else:
                                print(f"[{self.ts()}] ⚠ Warning: No new file detected for {candidate_id}")
                                # LOG as FAILED_NO_FILE
                                with open(log_file, "a", encoding="utf-8") as f:
                                    f.write(f"{name} | {candidate_id} | FAILED_NO_FILE | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                                already_logged_names.append(name.lower())
                            
                            # 5. Close Modal
                            try:
                                close_btn = self.driver.find_element(By.CSS_SELECTOR, ".modal .close, button.close")
                                if close_btn.is_displayed():
                                    close_btn.click()
                                    time.sleep(1)
                            except:
                                pass
                                
                            # 6. Unselect Checkbox
                            if checkbox.is_selected():
                                try: checkbox.click()
                                except: self.driver.execute_script("arguments[0].click();", checkbox)
                                time.sleep(1)
                                
                        except Exception as e:
                            print(f"[{self.ts()}] Error processing candidate {i}: {e}")
                            # Try to close modal if open
                            try:
                                self.driver.find_element(By.CSS_SELECTOR, ".modal .close, button.close").click()
                            except: pass
                            continue

                except Exception as e:
                    print(f"[{self.ts()}] Page processing error: {e}")

                time.sleep(2)
                
                # Check for next page
                try:
                    # User-provided specific selector for pagination
                    user_next_selector = "#id_insta_search > div > div.container > div > div > div > ul > li.nxt.paginationLastPage > a"
                    
                    found_next = False
                    try:
                        next_btn = self.driver.find_element(By.CSS_SELECTOR, user_next_selector)
                        if next_btn.is_displayed():
                            # Check if explicitly blocked/disabled
                            classes = (next_btn.get_attribute('class') or '').lower()
                            parent = next_btn.find_element(By.XPATH, "./..")
                            parent_classes = (parent.get_attribute('class') or '').lower()
                            
                            # Usually if it has "off" or "disabled" or if the li has a specific end-state class
                            if "off" not in parent_classes and "disabled" not in parent_classes:
                                print(f"[{self.ts()}] Clicking Next Page (Direct JS)...")
                                # Use direct JS as requested by user
                                self.driver.execute_script('document.querySelector("#id_insta_search > div > div.container > div > div > div > ul > li.nxt.paginationLastPage > a").click()')
                                
                                # STALENESS WAIT: Ensure the old page is gone
                                print(f"[{self.ts()}] Waiting for page reload (Staleness)...")
                                try:
                                    if first_row_elem:
                                        WebDriverWait(self.driver, 30).until(EC.staleness_of(first_row_elem))
                                    # Then wait for new rows to appear
                                    WebDriverWait(self.driver, 30).until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.cls_loop_chng")))
                                    
                                    time.sleep(2) # Small buffer for stability
                                    print(f"[{self.ts()}] Page reload detected (Staleness check passed).")
                                    
                                    page_num += 1
                                    found_next = True
                                except TimeoutException:
                                    print(f"[{self.ts()}] Page reload timeout. Assuming end of job.")
                                    break
                    except: pass
                    
                    if not found_next:
                        # Fallback to general selectors if user-provided didn't work
                        next_selectors = [
                            "a[title='Next']",
                            "li.nxt:not(.off) a",
                            "li.next a",
                            "//a[contains(text(), 'Next')]"
                        ]
                        for selector in next_selectors:
                            try:
                                if selector.startswith("//"):
                                    btn = self.driver.find_element(By.XPATH, selector)
                                else:
                                    btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                                
                                if btn.is_displayed():
                                    print(f"[{self.ts()}] Clicking Next Page (Fallback)...")
                                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                                    time.sleep(1)
                                    btn.click()
                                    time.sleep(5)
                                    page_num += 1
                                    found_next = True
                                    break
                            except: continue
                    
                    if not found_next:
                        print(f"[{self.ts()}] End reached for {job_title}. Moving to next job.")
                        break
                except Exception as e:
                    print(f"[{self.ts()}] Pagination error: {e}")
                    break
            
            print(f"\n[{self.ts()}] Job complete: processed candidates")
            
            # Update tracker
            job_tracker["last_run"] = datetime.now().isoformat()
            job_tracker["candidates"] = list(downloaded_candidates)
            
            # Close tab/window if we opened one
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
            else:
                 print(f"[{self.ts()}] Returning to Jobs Shared...")
                 self.driver.get(jobs_shared_url)
                 time.sleep(3)

            return downloaded_pages
            
        except Exception as e:
            print(f"[{self.ts()}] Error: {e}")
            import traceback
            traceback.print_exc()
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                    self.driver.switch_to.window(self.driver.window_handles[0])
                else:
                    self.driver.get(jobs_shared_url)
            except:
                pass
            return 0
    
    def run(self):
        """Main execution flow"""
        print("\n" + "=" * 60)
        print("SHINE.COM RESUME DOWNLOADER")
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Download path: {DOWNLOADS_BASE}")
        print("=" * 60 + "\n")
        
        try:
            self.setup_driver()
            
            if not self.login():
                print("Login failed!")
                return
            
            self.navigate_to_jobs_shared()
            
            jobs = self.get_jobs()
            print(f"\n[{self.ts()}] Found {len(jobs)} jobs with applicants")
            
            if not jobs:
                print("[WARNING] No jobs found!")
                print("Please navigate to Jobs Shared manually...")
                input("Press Enter when ready...")
                jobs = self.get_jobs()
            
            for i, job in enumerate(jobs):
                print(f"\n[{self.ts()}] --- Processing Job {i+1} of {len(jobs)} ---")
                try:
                    self.process_job(job)
                    self.save_tracker()
                except Exception as ex:
                    print(f"[{self.ts()}] Failed to process job {job['title']}: {ex}")
                    # Try to reset to Jobs Shared before next job
                    try:
                        self.driver.get(JOBS_SHARED_URL)
                        time.sleep(5)
                    except: pass
            
            print("\n" + "=" * 60)
            print("DOWNLOAD COMPLETE!")
            print("=" * 60 + "\n")
            
        except Exception as e:
            print(f"[ERROR] {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.save_tracker()
            print(f"[{self.ts()}] Closing browser automatically in 5 seconds...")
            time.sleep(5)
            if self.driver:
                self.driver.quit()


# Module-level run function for automation loader
def run():
    """Entry point for automation loader"""
    downloader = ShineResumeDownloader()
    downloader.run()
    return True


if __name__ == "__main__":
    downloader = ShineResumeDownloader()
    downloader.run()