"""
Dynamic Automation Loader for WorkMate Agent
Handles downloading, caching, and dynamically loading automations from server.
"""
import os
import json
import shutil
import importlib.util
import requests
import subprocess
import sys
import re
from datetime import datetime
from typing import Optional, Dict, List, Callable, Set

# ========== CONFIGURATION ==========
AUTOMATIONS_DIR = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WorkMate", "automations")
MANIFEST_FILE = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WorkMate", "automations_manifest.json")

# Map of import names to pip package names (for common mismatches)
IMPORT_TO_PACKAGE = {
    "cv2": "opencv-python",
    "PIL": "Pillow",
    "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4",
    "dateutil": "python-dateutil",
    "yaml": "pyyaml",
    "dotenv": "python-dotenv",
    "webdriver_manager": "webdriver-manager",
}

# Standard library modules (don't try to install these)
STDLIB_MODULES = {
    "os", "sys", "re", "json", "time", "datetime", "random", "math", "collections",
    "functools", "itertools", "operator", "string", "io", "pathlib", "shutil",
    "subprocess", "threading", "multiprocessing", "queue", "socket", "ssl",
    "email", "html", "urllib", "http", "ftplib", "smtplib", "base64", "hashlib",
    "hmac", "secrets", "logging", "warnings", "traceback", "types", "copy",
    "pprint", "dataclasses", "enum", "typing", "abc", "contextlib", "atexit",
    "gc", "inspect", "dis", "pickle", "shelve", "sqlite3", "csv", "configparser",
    "argparse", "getopt", "tempfile", "glob", "fnmatch", "stat", "fileinput",
    "gzip", "bz2", "zipfile", "tarfile", "struct", "codecs", "unicodedata",
    "difflib", "textwrap", "readline", "rlcompleter", "platform", "errno",
    "ctypes", "unittest", "doctest", "pdb", "profile", "timeit", "asyncio",
    "concurrent", "futures", "webbrowser", "uuid"
}

# Ensure directories exist
os.makedirs(AUTOMATIONS_DIR, exist_ok=True)


class AutomationLoader:
    """
    Handles dynamic loading of automation scripts from server.
    
    Features:
    - Check for updates from server
    - Download and cache automation scripts
    - Load and execute scripts dynamically
    - Clear old cache when updating
    """
    
    def __init__(self, server_url: str, token: str, company_id: str, log_callback: Callable = None):
        self.server_url = server_url
        self.token = token
        self.company_id = company_id
        self.log = log_callback or print
        self.installed_automations = self._load_manifest()
    
    def _load_manifest(self) -> Dict:
        """Load the local manifest of installed automations"""
        if os.path.exists(MANIFEST_FILE):
            try:
                with open(MANIFEST_FILE, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"automations": {}}
    
    def _save_manifest(self):
        """Save the manifest of installed automations"""
        os.makedirs(os.path.dirname(MANIFEST_FILE), exist_ok=True)
        with open(MANIFEST_FILE, 'w') as f:
            json.dump(self.installed_automations, f, indent=2)
    
    def get_headers(self) -> Dict:
        """Get authorization headers"""
        return {"Authorization": f"Bearer {self.token}"}
    
    def check_for_updates(self) -> List[Dict]:
        """
        Check server for available updates.
        Returns list of automations that need updating.
        """
        try:
            # Get currently installed versions and sizes
            installed = {}
            installed_sizes = {}
            for auto_id, info in self.installed_automations.get("automations", {}).items():
                installed[auto_id] = info.get("version", "0.0.0")
                # Calculate current file size
                auto_dir = info.get("path", "")
                if auto_dir:
                    script_path = os.path.join(auto_dir, "automation.py")
                    if os.path.exists(script_path):
                        installed_sizes[auto_id] = os.path.getsize(script_path)
            
            # Check with server
            response = requests.post(
                f"{self.server_url}/api/automations/check-updates",
                headers=self.get_headers(),
                json={
                    "company_id": self.company_id,
                    "installed": installed,
                    "installed_sizes": installed_sizes
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                updates = data.get("updates_available", [])
                if updates:
                    self.log(f"📦 {len(updates)} update(s) available")
                return updates
            else:
                self.log(f"⚠️ Failed to check updates: {response.status_code}")
                return []
                
        except Exception as e:
            self.log(f"⚠️ Error checking updates: {e}")
            return []
    
    def download_automation(self, automation_id: str) -> bool:
        """
        Download an automation from server and install it locally.
        Clears old cache before installing.
        """
        try:
            self.log(f"⬇️ Downloading {automation_id}...")
            
            # Create automation directory
            auto_dir = os.path.join(AUTOMATIONS_DIR, self.company_id, automation_id)
            
            # Clear old cache if exists
            if os.path.exists(auto_dir):
                self.log(f"🗑️ Clearing old cache for {automation_id}")
                shutil.rmtree(auto_dir)
            
            os.makedirs(auto_dir, exist_ok=True)
            
            # Download manifest first
            manifest_response = requests.get(
                f"{self.server_url}/api/automations/download-manifest/{self.company_id}/{automation_id}",
                headers=self.get_headers(),
                timeout=30
            )
            
            if manifest_response.status_code != 200:
                self.log(f"❌ Failed to download manifest: {manifest_response.status_code}")
                return False
            
            # Save manifest
            manifest = manifest_response.json()
            manifest_path = os.path.join(auto_dir, "manifest.json")
            with open(manifest_path, 'w') as f:
                json.dump(manifest, f, indent=2)
            
            # Download automation script
            script_response = requests.get(
                f"{self.server_url}/api/automations/download/{self.company_id}/{automation_id}",
                headers=self.get_headers(),
                timeout=60
            )
            
            if script_response.status_code != 200:
                self.log(f"❌ Failed to download script: {script_response.status_code}")
                return False
            
            # Save script
            script_path = os.path.join(auto_dir, "automation.py")
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(script_response.text)
            
            # Check and install dependencies
            self.log(f"📦 Checking dependencies...")
            self.install_dependencies(script_path)
            
            # Update local manifest
            if "automations" not in self.installed_automations:
                self.installed_automations["automations"] = {}
            
            self.installed_automations["automations"][automation_id] = {
                "version": manifest.get("version", "1.0.0"),
                "name": manifest.get("name", automation_id),
                "task_type": manifest.get("task_type", automation_id),
                "installed_at": datetime.now().isoformat(),
                "path": auto_dir
            }
            
            self._save_manifest()
            
            self.log(f"✅ Installed {automation_id} v{manifest.get('version', '1.0.0')}")
            return True
            
        except Exception as e:
            self.log(f"❌ Error downloading {automation_id}: {e}")
            return False
    
    def normalize_task_type(self, task_type: str) -> str:
        """
        Normalize task type to a standard format.
        Converts slashes to underscores, removes 'creation' suffix variations, etc.
        """
        # Replace slashes and other separators with underscores
        normalized = task_type.replace("/", "_").replace("-", "_").replace(" ", "_").lower()
        
        # Task type aliases mapping
        aliases = {
            "party_transporter_creation": "party_transporter",
            "partytransporter_creation": "party_transporter",
            "party_creation": "party_transporter",
            "transporter_creation": "party_transporter",
            "vehicle_creation": "vehicle_creation",
            "vehicle": "vehicle_creation",
        }
        
        return aliases.get(normalized, normalized)
    
    def get_automation_path(self, task_type: str) -> Optional[str]:
        """
        Get the path to an automation script based on task type.
        Returns None if not found.
        """
        # Normalize the task type first
        normalized_type = self.normalize_task_type(task_type)
        self.log(f"🔍 Looking for automation: {task_type} -> {normalized_type}")
        
        # First, check installed automations from manifest
        for auto_id, info in self.installed_automations.get("automations", {}).items():
            info_task_type = self.normalize_task_type(info.get("task_type", ""))
            if info_task_type == normalized_type:
                auto_dir = os.path.join(AUTOMATIONS_DIR, self.company_id, auto_id)
                script_path = os.path.join(auto_dir, "automation.py")
                if os.path.exists(script_path):
                    self.log(f"✅ Found in local cache: {script_path}")
                    return script_path
        
        # Fallback: Check the backend automations directory
        # This is for automations that haven't been downloaded via OTA yet
        local_paths = [
            os.path.join(os.path.dirname(__file__), "WORKMATE", "backend", "automations", self.company_id, normalized_type, "automation.py"),
            os.path.join(os.path.dirname(__file__), "WORKMATE", "backend", "automations", self.company_id, task_type.replace("/", "_"), "automation.py"),
        ]
        
        for local_path in local_paths:
            if os.path.exists(local_path):
                self.log(f"✅ Found in local directory: {local_path}")
                return local_path
        
        return None

    
    def extract_imports(self, script_path: str) -> Set[str]:
        """
        Extract all import statements from a Python script.
        Returns set of top-level module names.
        """
        imports = set()
        
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Match 'import xxx' statements
            import_pattern = r'^import\s+([a-zA-Z_][a-zA-Z0-9_]*)'
            for match in re.finditer(import_pattern, content, re.MULTILINE):
                imports.add(match.group(1))
            
            # Match 'from xxx import yyy' statements
            from_pattern = r'^from\s+([a-zA-Z_][a-zA-Z0-9_]*)'
            for match in re.finditer(from_pattern, content, re.MULTILINE):
                imports.add(match.group(1))
                
        except Exception as e:
            self.log(f"⚠️ Error parsing imports: {e}")
        
        return imports
    
    def install_dependencies(self, script_path: str):
        """
        Check imports in a script and install any missing packages.
        """
        imports = self.extract_imports(script_path)
        missing = []
        
        for module_name in imports:
            # Skip standard library modules
            if module_name in STDLIB_MODULES:
                continue
            
            # Check if module is installed
            try:
                importlib.import_module(module_name)
            except ImportError:
                # Module not installed - get package name
                package_name = IMPORT_TO_PACKAGE.get(module_name, module_name)
                missing.append((module_name, package_name))
        
        if not missing:
            self.log(f"✅ All dependencies are installed")
            return
        
        self.log(f"📦 Installing {len(missing)} missing package(s)...")
        
        for module_name, package_name in missing:
            try:
                self.log(f"   Installing {package_name}...")
                result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", package_name],
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                if result.returncode == 0:
                    self.log(f"   ✅ Installed {package_name}")
                else:
                    self.log(f"   ❌ Failed to install {package_name}: {result.stderr[:100]}")
            except Exception as e:
                self.log(f"   ❌ Error installing {package_name}: {e}")
    
    def run_automation(self, task_type: str) -> bool:
        """
        Dynamically load and run an automation based on task type.
        """
        script_path = self.get_automation_path(task_type)
        
        if not script_path:
            self.log(f"⚠️ No automation found for task type: {task_type}")
            return False
        
        try:
            self.log(f"📜 Loading automation from: {os.path.basename(script_path)}")
            
            # Dynamically load the module
            spec = importlib.util.spec_from_file_location("automation", script_path)
            if spec is None or spec.loader is None:
                self.log(f"❌ Failed to load module spec")
                return False
            
            module = importlib.util.module_from_spec(spec)
            
            # Add the script's directory to sys.path for local imports
            import sys
            script_dir = os.path.dirname(script_path)
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            
            # Execute the module
            spec.loader.exec_module(module)
            
            # Look for the main run function
            # Try different common function names
            run_func = None
            for func_name in ['run_automation', 'run_parties_automation', 'run', 'main']:
                if hasattr(module, func_name):
                    run_func = getattr(module, func_name)
                    break
            
            if run_func is None:
                self.log(f"❌ No run function found in automation")
                return False
            
            # Run the automation
            self.log(f"🚀 Executing automation...")
            run_func()
            
            self.log(f"✅ Automation completed successfully")
            return True
            
        except Exception as e:
            self.log(f"❌ Error running automation: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def list_installed(self) -> List[Dict]:
        """List all installed automations"""
        result = []
        for auto_id, info in self.installed_automations.get("automations", {}).items():
            result.append({
                "id": auto_id,
                "name": info.get("name", auto_id),
                "version": info.get("version", "unknown"),
                "task_type": info.get("task_type", "unknown"),
                "installed_at": info.get("installed_at", "unknown")
            })
        return result
    
    def get_task_type_for_task(self, task_name: str) -> Optional[str]:
        """
        Determine the task type based on task name.
        This maps task names to automation task_types.
        """
        task_lower = task_name.lower()
        
        if "party" in task_lower or "transporter" in task_lower:
            return "party_transporter"
        elif "vehicle" in task_lower:
            return "vehicle_creation"
        
        # Return None if no match - caller should handle fallback
        return None
    
    def sync_automations(self, auto_approve: bool = False) -> List[Dict]:
        """
        Check for updates and optionally download them.
        Returns list of pending updates (if auto_approve is False).
        """
        updates = self.check_for_updates()
        
        if not updates:
            self.log("✅ All automations up to date")
            return []
        
        if auto_approve:
            for update in updates:
                self.download_automation(update["id"])
            return []
        
        return updates


# ========== HELPER FUNCTIONS ==========

def get_company_id_for_user(server_url: str, token: str) -> Optional[str]:
    """Get the company ID for the logged-in user"""
    try:
        response = requests.get(
            f"{server_url}/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("company_id", "kss")  # Default to kss for now
        return "kss"  # Default fallback
    except:
        return "kss"


if __name__ == "__main__":
    # Test the loader
    print("Testing AutomationLoader...")
    
    loader = AutomationLoader(
        server_url="https://workmate.ai.workboosterai.com",
        token="test",
        company_id="kss",
        log_callback=print
    )
    
    print("\nInstalled automations:")
    for auto in loader.list_installed():
        print(f"  - {auto['name']} v{auto['version']}")
