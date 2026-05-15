"""
Project Runner for JarvisCoder
Automatically runs projects, detects errors, fixes them, and provides user feedback
"""

import subprocess
import threading
import time
import json
import webbrowser
import queue
import re
from pathlib import Path
from loguru import logger
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.live import Live
from rich.text import Text

from error_detector import ErrorDetector

console = Console()

class ProjectRunner:
    def __init__(self):
        self.error_detector = ErrorDetector()
        self.running_processes = {}
        self.current_project = None
        self.execution_log = []
        self.output_queue = queue.Queue()
        self.error_queue = queue.Queue()
        self.monitoring_active = False
        self.error_patterns = {
            "flutter": [
                r"error:",
                r"Error:", 
                r"failed",
                r"Exception:",
                r"Target of URI",
                r"Undefined class",
                r"argument_type",
                r"missing_required_argument",
                r"Build failed",
                r"Compilation failed",
                r"Unhandled exception:",
                r"Failed to compile"
            ],
            "python": [
                r"Error:",
                r"Exception:", 
                r"Traceback",
                r"ModuleNotFoundError",
                r"ImportError",
                r"SyntaxError",
                r"NameError",
                r"TypeError",
                r"ValueError"
            ]
        }
    
    def run_project(self, project_path: str, technology: str, platform: str = "auto") -> dict:
        """Run a project with automatic error detection and fixing"""
        project_path = Path(project_path)
        self.current_project = {
            "path": project_path,
            "technology": technology,
            "platform": platform,
            "status": "starting",
            "start_time": datetime.now()
        }
        
        console.print(Panel(
            f"[🚀] Starting Project Runner\n"
            f"📁 Project: {project_path.name}\n"
            f"🔧 Technology: {technology}\n"
            f"📱 Platform: {platform}",
            title="Jarvis Coder - Project Runner"
        ))
        
        try:
            # 1. Check if project exists and has files
            if not project_path.exists():
                return {
                    "success": False,
                    "error": f"Project directory not found: {project_path}",
                    "project_path": str(project_path),
                    "technology": technology,
                    "platform": platform
                }
            
            # 2. Detect and fix errors in existing files
            console.print("[🔍] Detecting and fixing errors in existing project...")
            self._fix_existing_errors(project_path, technology)
            
            # 3. Determine best platform
            target_platform = self._determine_platform(project_path, technology, platform)
            
            # 4. Run the project
            result = self._execute_project(project_path, technology, target_platform)
            
            # 5. Monitor for errors
            if result["success"]:
                console.print("[✅] Project started successfully!")
                self._monitor_project(project_path, technology, target_platform)
            
            return result
            
        except Exception as e:
            logger.error(f"Project runner failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "project_path": str(project_path),
                "technology": technology,
                "platform": platform
            }
    
    def _fix_existing_errors(self, project_path: Path, technology: str):
        """Fix errors in existing project files without rebuilding"""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing existing project...", total=None)
            
            # Check if project has files
            files = list(project_path.rglob("*"))
            file_count = len([f for f in files if f.is_file()])
            
            if file_count == 0:
                console.print("[❌] No files found in project")
                return
            
            progress.update(task, description=f"Found {file_count} files")
            
            # Detect errors in existing files
            progress.update(task, description="Detecting errors...")
            error_result = self.error_detector.detect_errors(project_path, technology)
            errors = error_result["errors"]
            
            progress.update(task, description=f"Found {len(errors)} errors")
            
            if errors:
                progress.update(task, description=f"Fixing errors in-place...")
                
                # Fix errors in existing files
                fix_result = self.error_detector.auto_fix_errors(project_path, technology)
                
                successful_fixes = len([r for r in fix_result["fix_results"] if r["status"] == "fixed"])
                progress.update(task, description=f"Fixed {successful_fixes} errors")
                
                # Show detailed fix summary
                console.print(f"[🔧] Fixed {successful_fixes}/{len(errors)} errors in existing files")
                
                # Show specific fixes applied
                if successful_fixes > 0:
                    console.print("\n📋 Detailed Error Fixes:")
                    for i, fix_result in enumerate(fix_result["fix_results"], 1):
                        if fix_result["status"] == "fixed":
                            file_name = fix_result.get("error", {}).get("file", "Unknown file")
                            fix_description = fix_result.get("fix_applied", "Unknown fix")
                            console.print(f"   {i}. 📁 {file_name}")
                            console.print(f"      🔧 {fix_description}")
                    
                    console.print(f"\n✅ Total fixes applied: {successful_fixes}")
                else:
                    console.print("📋 No fixes were needed")
                
                # Install dependencies if needed (only if missing)
                if technology == "flutter":
                    if not (project_path / ".dart_tool").exists():
                        progress.update(task, description="Installing Flutter dependencies...")
                        subprocess.run(["flutter", "pub", "get"], cwd=project_path, capture_output=True, shell=True)
                elif technology == "python":
                    if (project_path / "requirements.txt").exists():
                        progress.update(task, description="Checking Python dependencies...")
                        subprocess.run(["pip", "install", "-r", "requirements.txt"], cwd=project_path, capture_output=True, shell=True)
                elif technology in ["javascript", "typescript"]:
                    if (project_path / "package.json").exists() and not (project_path / "node_modules").exists():
                        progress.update(task, description="Installing Node dependencies...")
                        subprocess.run(["npm", "install"], cwd=project_path, capture_output=True, shell=True)
            else:
                console.print("[✅] No errors found in existing project")
            
            progress.update(task, description="Project ready to run!")
    
    def _determine_platform(self, project_path: Path, technology: str, platform: str) -> str:
        """Determine the best platform to run the project"""
        if platform != "auto":
            return platform
        
        # Auto-detect best platform
        if technology == "flutter":
            # Check available platforms
            try:
                result = subprocess.run(["flutter", "devices"], capture_output=True, text=True, shell=True)
                devices = result.stdout
                
                if "Chrome" in devices:
                    return "chrome"
                elif "Windows" in devices:
                    return "windows"
                elif "Android" in devices:
                    return "android"
                else:
                    return "chrome"  # Default to web
            except:
                return "chrome"
        
        elif technology == "html":
            return "browser"
        
        elif technology == "python":
            return "terminal"
        
        elif technology in ["javascript", "typescript"]:
            return "node"
        
        else:
            return "terminal"
    
    def _execute_project(self, project_path: Path, technology: str, platform: str) -> dict:
        """Execute the project on the specified platform"""
        try:
            if technology == "flutter":
                return self._run_flutter_project(project_path, platform)
            elif technology == "html":
                return self._run_html_project(project_path, platform)
            elif technology == "python":
                return self._run_python_project(project_path, platform)
            elif technology in ["javascript", "typescript"]:
                return self._run_node_project(project_path, platform)
            else:
                return self._run_generic_project(project_path, technology, platform)
                
        except Exception as e:
            logger.error(f"Project execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": platform
            }
    
    def _read_output_realtime(self, process, technology: str):
        """Read process output in real-time and detect errors"""
        def output_reader():
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    # Add to output queue for display
                    self.output_queue.put(output.strip())
                    
                    # Check for errors in real-time
                    if technology in self.error_patterns:
                        for pattern in self.error_patterns[technology]:
                            if re.search(pattern, output, re.IGNORECASE):
                                self.error_queue.put({
                                    "type": "runtime_error",
                                    "message": output.strip(),
                                    "pattern": pattern,
                                    "timestamp": datetime.now()
                                })
                                break
                
                # Also check stderr
                error_output = process.stderr.readline()
                if error_output:
                    self.output_queue.put(f"ERROR: {error_output.strip()}")
                    self.error_queue.put({
                        "type": "stderr_error",
                        "message": error_output.strip(),
                        "timestamp": datetime.now()
                    })
        
        # Start output reader thread
        output_thread = threading.Thread(target=output_reader)
        output_thread.daemon = True
        output_thread.start()
        
        return output_thread
    
    def _monitor_and_fix_errors(self, project_path: Path, technology: str):
        """Monitor for errors and fix them automatically"""
        console.print("[🔍] Starting real-time error monitoring...")
        
        while self.monitoring_active:
            try:
                # Check for new errors
                while not self.error_queue.empty():
                    error = self.error_queue.get()
                    console.print(f"[❌] Error detected: {error['message']}")
                    
                    # Attempt to fix the error
                    fix_result = self._auto_fix_error(error, project_path, technology)
                    if fix_result["success"]:
                        console.print(f"[✅] Auto-fixed: {fix_result['fix_description']}")
                    else:
                        console.print(f"[⚠️] Could not auto-fix: {error['message']}")
                
                time.sleep(1)  # Check every second
                
            except Exception as e:
                logger.error(f"Error monitoring failed: {e}")
                break
    
    def _auto_fix_error(self, error: dict, project_path: Path, technology: str) -> dict:
        """Automatically fix detected errors"""
        error_message = error["message"].lower()
        
        if technology == "flutter":
            # Flutter-specific fixes
            if "dependency" in error_message or "dependencies not found" in error_message:
                result = subprocess.run(
                    ["flutter", "pub", "get"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                return {
                    "success": result.returncode == 0,
                    "fix_description": "Installed missing dependencies with 'flutter pub get'"
                }
            
            elif "build failed" in error_message or "compilation failed" in error_message:
                # Try clean and rebuild
                subprocess.run(["flutter", "clean"], cwd=project_path, shell=True)
                result = subprocess.run(
                    ["flutter", "pub", "get"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                return {
                    "success": result.returncode == 0,
                    "fix_description": "Cleaned and rebuilt project with 'flutter clean && flutter pub get'"
                }
            
            elif "target of uri" in error_message:
                # Fix import issues
                return self._fix_flutter_imports(project_path)
        
        elif technology == "python":
            # Python-specific fixes
            if "modulenotfounderror" in error_message:
                # Extract module name and install it
                module_match = re.search(r"modulenotfounderror: no module named '([^']+)'", error_message)
                if module_match:
                    module_name = module_match.group(1)
                    result = subprocess.run(
                        ["pip", "install", module_name],
                        capture_output=True,
                        text=True,
                        shell=True
                    )
                    return {
                        "success": result.returncode == 0,
                        "fix_description": f"Installed missing module '{module_name}'"
                    }
        
        return {
            "success": False,
            "fix_description": "No auto-fix available for this error"
        }
    
    def _fix_flutter_imports(self, project_path: Path) -> dict:
        """Fix Flutter import issues"""
        try:
            # Find all dart files
            dart_files = list(project_path.rglob("*.dart"))
            
            for dart_file in dart_files:
                with open(dart_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Fix common import issues
                # This is a simplified version - you can expand it
                if "package:your_project_name/" in content:
                    # Replace with correct package name from pubspec.yaml
                    pubspec_path = project_path / "pubspec.yaml"
                    if pubspec_path.exists():
                        with open(pubspec_path, 'r') as f:
                            pubspec_content = f.read()
                            # Extract package name (simplified)
                            import re
                            name_match = re.search(r'name:\s*(.+)', pubspec_content)
                            if name_match:
                                package_name = name_match.group(1).strip()
                                content = content.replace("package:your_project_name/", f"package:{package_name}/")
                                
                                with open(dart_file, 'w', encoding='utf-8') as f:
                                    f.write(content)
            
            return {
                "success": True,
                "fix_description": "Fixed Flutter import paths"
            }
        except Exception as e:
            return {
                "success": False,
                "fix_description": f"Failed to fix imports: {str(e)}"
            }
    
    def _run_flutter_project(self, project_path: Path, platform: str) -> dict:
        """Run Flutter project with real-time monitoring"""
        console.print(f"[📱] Running Flutter project on {platform}...")
        
        if platform == "chrome":
            # Run on Chrome with real-time monitoring
            process = subprocess.Popen(
                ["flutter", "run", "-d", "chrome", "--web-port=8080"],
                cwd=project_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Start real-time output reading
            output_thread = self._read_output_realtime(process, "flutter")
            
            # Start error monitoring
            self.monitoring_active = True
            monitor_thread = threading.Thread(
                target=self._monitor_and_fix_errors,
                args=(project_path, "flutter")
            )
            monitor_thread.daemon = True
            monitor_thread.start()
            
            # Wait for build to complete or error
            console.print("[⏳] Waiting for Flutter build to complete...")
            
            # Display real-time output
            start_time = time.time()
            while time.time() - start_time < 30:  # Wait max 30 seconds
                try:
                    while not self.output_queue.empty():
                        output = self.output_queue.get_nowait()
                        console.print(f"[📟] {output}")
                    
                    if process.poll() is not None:
                        break
                    
                    time.sleep(0.5)
                except:
                    pass
            
            # Check final status
            if process.poll() is None:
                console.print("[🌐] Flutter app running on: http://localhost:8080")
                webbrowser.open("http://localhost:8080")
                
                self.running_processes["flutter"] = process
                return {
                    "success": True,
                    "platform": "chrome",
                    "url": "http://localhost:8080",
                    "process": process,
                    "monitoring_active": True
                }
            else:
                self.monitoring_active = False
                stdout, stderr = process.communicate()
                return {
                    "success": False,
                    "error": stderr or stdout,
                    "platform": "chrome",
                    "monitoring_active": False
                }
        
        elif platform == "windows":
            # Run on Windows desktop
            process = subprocess.Popen(
                ["flutter", "run", "-d", "windows"],
                cwd=project_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=True
            )
            
            self.running_processes["flutter"] = process
            return {
                "success": True,
                "platform": "windows",
                "process": process
            }
        
        elif platform == "android":
            # Run on Android device/emulator
            process = subprocess.Popen(
                ["flutter", "run", "-d", "android"],
                cwd=project_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=True
            )
            
            self.running_processes["flutter"] = process
            return {
                "success": True,
                "platform": "android",
                "process": process
            }
        
        else:
            return {
                "success": False,
                "error": f"Unsupported platform: {platform}",
                "platform": platform
            }
    
    def _run_html_project(self, project_path: Path, platform: str) -> dict:
        """Run HTML project"""
        console.print("[🌐] Running HTML project...")
        
        # Find index.html
        index_file = project_path / "index.html"
        if not index_file.exists():
            # Search for HTML files
            html_files = list(project_path.rglob("*.html"))
            if html_files:
                index_file = html_files[0]
            else:
                return {
                    "success": False,
                    "error": "No HTML file found",
                    "platform": "browser"
                }
        
        # Open in browser
        webbrowser.open(f"file://{index_file.absolute()}")
        
        console.print(f"[🌐] HTML app opened: {index_file.name}")
        
        return {
            "success": True,
            "platform": "browser",
            "file": str(index_file)
        }
    
    def _run_python_project(self, project_path: Path, platform: str) -> dict:
        """Run Python project"""
        console.print("[🐍] Running Python project...")
        
        # Find main Python file
        main_files = ["main.py", "app.py", "run.py"]
        main_file = None
        
        for filename in main_files:
            file_path = project_path / filename
            if file_path.exists():
                main_file = file_path
                break
        
        if not main_file:
            # Search for Python files
            py_files = list(project_path.rglob("*.py"))
            if py_files:
                main_file = py_files[0]
            else:
                return {
                    "success": False,
                    "error": "No Python file found",
                    "platform": "terminal"
                }
        
        # Run Python script
        process = subprocess.Popen(
            ["python", str(main_file)],
            cwd=project_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=True
        )
        
        self.running_processes["python"] = process
        
        console.print(f"[🐍] Python app running: {main_file.name}")
        
        return {
            "success": True,
            "platform": "terminal",
            "file": str(main_file),
            "process": process
        }
    
    def _run_node_project(self, project_path: Path, platform: str) -> dict:
        """Run Node.js project"""
        console.print("[📦] Running Node.js project...")
        
        # Check package.json for scripts
        package_json = project_path / "package.json"
        if package_json.exists():
            try:
                with open(package_json, 'r') as f:
                    package_data = json.load(f)
                
                scripts = package_data.get("scripts", {})
                
                # Try common scripts
                script_names = ["start", "dev", "run"]
                for script_name in script_names:
                    if script_name in scripts:
                        process = subprocess.Popen(
                            ["npm", "run", script_name],
                            cwd=project_path,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            shell=True
                        )
                        
                        self.running_processes["node"] = process
                        
                        console.print(f"[📦] Node.js app running with script: {script_name}")
                        
                        return {
                            "success": True,
                            "platform": "node",
                            "script": script_name,
                            "process": process
                        }
            except:
                pass
        
        # Fallback to running main file
        main_files = ["index.js", "app.js", "main.js", "server.js"]
        main_file = None
        
        for filename in main_files:
            file_path = project_path / filename
            if file_path.exists():
                main_file = file_path
                break
        
        if main_file:
            process = subprocess.Popen(
                ["node", str(main_file)],
                cwd=project_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=True
            )
            
            self.running_processes["node"] = process
            
            console.print(f"[📦] Node.js app running: {main_file.name}")
            
            return {
                "success": True,
                "platform": "node",
                "file": str(main_file),
                "process": process
            }
        
        return {
            "success": False,
            "error": "No Node.js entry point found",
            "platform": "node"
        }
    
    def _run_generic_project(self, project_path: Path, technology: str, platform: str) -> dict:
        """Run generic project"""
        console.print(f"[🔧] Running {technology} project...")
        
        return {
            "success": False,
            "error": f"Generic runner not implemented for {technology}",
            "platform": platform
        }
    
    def _monitor_project(self, project_path: Path, technology: str, platform: str):
        """Monitor running project for errors"""
        def monitor():
            while True:
                time.sleep(5)  # Check every 5 seconds
                
                # Check if process is still running
                for tech, process in self.running_processes.items():
                    if process.poll() is not None:
                        # Process terminated
                        stdout, stderr = process.communicate()
                        
                        console.print(Panel(
                            f"[❌] Project terminated\n"
                            f"🔧 Technology: {tech}\n"
                            f"📱 Platform: {platform}\n"
                            f"📋 Error: {stderr[:200]}",
                            title="Jarvis Coder - Project Error"
                        ))
                        
                        # Try to fix and restart
                        self._handle_project_error(project_path, technology, platform, stderr)
                        
                        break
        
        # Start monitoring in background thread
        monitor_thread = threading.Thread(target=monitor, daemon=True)
        monitor_thread.start()
    
    def _handle_project_error(self, project_path: Path, technology: str, platform: str, error: str):
        """Handle project error and attempt to fix"""
        console.print("[🔧] Attempting to fix project error...")
        
        # Detect and fix errors
        fix_result = self.error_detector.auto_fix_errors(project_path, technology)
        
        successful_fixes = len([r for r in fix_result["fix_results"] if r["status"] == "fixed"])
        
        if successful_fixes > 0:
            console.print(f"[🔧] Fixed {successful_fixes} errors, restarting project...")
            
            # Restart the project
            time.sleep(2)
            result = self._execute_project(project_path, technology, platform)
            
            if result["success"]:
                console.print("[✅] Project restarted successfully!")
                self._monitor_project(project_path, technology, platform)
            else:
                console.print(f"[❌] Restart failed: {result['error']}")
        else:
            console.print("[❌] Could not fix errors automatically")
            console.print("[📋] Manual intervention required")
    
    def stop_project(self, technology: str = None):
        """Stop running project(s)"""
        if technology:
            if technology in self.running_processes:
                process = self.running_processes[technology]
                process.terminate()
                del self.running_processes[technology]
                console.print(f"[🛑] Stopped {technology} project")
        else:
            # Stop all projects
            for tech, process in self.running_processes.items():
                process.terminate()
            self.running_processes.clear()
            console.print("[🛑] Stopped all projects")
    
    def get_project_status(self) -> dict:
        """Get status of running projects"""
        return {
            "running_projects": len(self.running_processes),
            "projects": {
                tech: {
                    "pid": process.pid,
                    "running": process.poll() is None
                }
                for tech, process in self.running_processes.items()
            },
            "current_project": self.current_project
        }
