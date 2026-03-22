import json
import ast
import subprocess
import sys
import time
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import requests
from loguru import logger

class FeatureBuilder:
    """Auto Feature Builder - Makes JARVIS self-expanding"""
    
    def __init__(self):
        self.jarvis_root = Path("C:/JARVIS")
        self.capabilities_file = self.jarvis_root / "core" / "capabilities.json"
        self.features_log = self.jarvis_root / "logs" / "features_built.log"
        self.requirements_file = self.jarvis_root / "requirements.txt"
        self.main_py = self.jarvis_root / "main.py"
        
        # Ensure directories exist
        self.capabilities_file.parent.mkdir(exist_ok=True)
        self.features_log.parent.mkdir(exist_ok=True)
        
        # Initialize capabilities if not exists
        self._initialize_capabilities()
        
        # Feature build statistics
        self.features_built_count = self._get_features_built_count()
        
    def _initialize_capabilities(self):
        """Initialize capabilities.json with current JARVIS features"""
        if not self.capabilities_file.exists():
            initial_capabilities = {
                "voice_engine": {
                    "name": "Voice Engine",
                    "description": "Voice command processing and speech synthesis",
                    "module": "voice.voice_engine",
                    "triggers": ["jarvis", "hey jarvis"]
                },
                "memory_system": {
                    "name": "Memory System", 
                    "description": "ChromaDB-based memory and knowledge storage",
                    "module": "memory.jarvis_memory",
                    "triggers": ["remember", "recall", "what do you know about"]
                },
                "owner_security": {
                    "name": "Owner Security",
                    "description": "Biometric authentication and access control",
                    "module": "security.owner_auth", 
                    "triggers": ["authenticate", "verify identity"]
                },
                "threat_detection": {
                    "name": "Threat Detection",
                    "description": "Real-time security threat monitoring",
                    "module": "security.threat_detector",
                    "triggers": ["threat scan", "security check"]
                },
                "self_healing": {
                    "name": "Self Healing",
                    "description": "Automatic error recovery and system repair",
                    "module": "core.self_healer",
                    "triggers": ["heal system", "repair errors"]
                },
                "osint_module": {
                    "name": "OSINT Module",
                    "description": "Open-source intelligence gathering",
                    "module": "intelligence.people_intel",
                    "triggers": ["investigate", "lookup information"]
                },
                "surveillance": {
                    "name": "Surveillance System",
                    "description": "Camera monitoring with YOLOv8 detection",
                    "module": "surveillance.camera_system",
                    "triggers": ["show camera", "surveillance status"]
                },
                "mobile_server": {
                    "name": "Mobile Server",
                    "description": "WebSocket server for mobile app communication",
                    "module": "server.jarvis_server",
                    "triggers": ["mobile status", "connect app"]
                }
            }
            
            with open(self.capabilities_file, 'w') as f:
                json.dump(initial_capabilities, f, indent=2)
            
            logger.info("Initialized capabilities.json with core JARVIS features")
    
    def _get_features_built_count(self) -> int:
        """Count how many features have been built"""
        if not self.features_log.exists():
            return 0
        
        try:
            with open(self.features_log, 'r') as f:
                return len([line for line in f if line.strip()])
        except:
            return 0
    
    def check_capability(self, command: str) -> bool:
        """Check if JARVIS has the capability for a command"""
        try:
            with open(self.capabilities_file, 'r') as f:
                capabilities = json.load(f)
            
            command_lower = command.lower()
            
            # Check against all triggers
            for cap_name, cap_data in capabilities.items():
                for trigger in cap_data.get('triggers', []):
                    if trigger.lower() in command_lower:
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking capabilities: {e}")
            return False
    
    def estimate_build_time(self, complexity: str) -> str:
        """Estimate build time based on complexity"""
        time_estimates = {
            "simple": "2-3",
            "moderate": "5-8", 
            "complex": "10-15"
        }
        return time_estimates.get(complexity, "5-8")
    
    def analyze_request_complexity(self, request: str) -> str:
        """Analyze request to determine complexity"""
        simple_keywords = ["show", "list", "get", "check", "status"]
        complex_keywords = ["integrate", "implement", "create system", "build api", "machine learning"]
        
        request_lower = request.lower()
        
        if any(keyword in request_lower for keyword in simple_keywords):
            return "simple"
        elif any(keyword in request_lower for keyword in complex_keywords):
            return "complex"
        else:
            return "moderate"
    
    def generate_module_name(self, request: str) -> str:
        """Generate appropriate module name from request"""
        # Extract key terms and create snake_case name
        words = re.findall(r'\b\w+\b', request.lower())
        
        # Filter out common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'build', 'create', 'make'}
        key_words = [w for w in words if w not in stop_words and len(w) > 2]
        
        if not key_words:
            return "auto_feature"
        
        # Take first 2-3 key words
        module_name = "_".join(key_words[:3])
        
        # Ensure valid Python identifier
        module_name = re.sub(r'[^a-zA-Z0-9_]', '', module_name)
        
        return module_name or "auto_feature"
    
    def determine_best_location(self, request: str) -> Path:
        """Determine best location for new module based on request type"""
        request_lower = request.lower()
        
        if any(keyword in request_lower for keyword in ["integrate", "connect", "api", "service", "device"]):
            return self.jarvis_root / "integrations"
        elif any(keyword in request_lower for keyword in ["analyze", "intelligence", "search", "investigate", "data"]):
            return self.jarvis_root / "intelligence"
        else:
            return self.jarvis_root / "core"
    
    def call_ollama_for_code(self, request: str, module_name: str, location: Path) -> Optional[str]:
        """Call Ollama llama3.2 to generate Python code"""
        
        system_prompt = """You are an expert Python developer building modules for JARVIS AI assistant on Windows 11.
JARVIS uses: FastAPI, ChromaDB, Ollama, OpenCV, SQLite, YOLOv8, InsightFace.
Always use pathlib for paths. Always add loguru logging.
Return ONLY complete Python code, no explanation.
The code must include:
- A main class with the same name as module_name (CamelCase)
- Error handling with try/except blocks
- Loguru logging throughout
- A method called process_command that accepts voice commands
- Proper imports at the top
- If it's an integration, include connection logic
- If it's intelligence, include data processing logic
- If it's core, include system functionality"""

        user_prompt = f"""Build a Python module for JARVIS that does: {request}
Module name: {module_name}.py
Save location: {location}
Must include: error handling, logging, a main class, and voice command triggers."""

        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "llama3.2",
                    "system": system_prompt,
                    "prompt": user_prompt,
                    "stream": False
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                code = result.get('response', '').strip()
                
                # Clean up any markdown code blocks
                if code.startswith('```python'):
                    code = code[9:]
                if code.startswith('```'):
                    code = code[3:]
                if code.endswith('```'):
                    code = code[:-3]
                
                return code.strip()
            else:
                logger.error(f"Ollama request failed: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            return None
    
    def extract_imports(self, code: str) -> List[str]:
        """Extract import statements from generated code"""
        imports = []
        
        # Match regular imports
        for match in re.finditer(r'^import\s+([^\s]+)', code, re.MULTILINE):
            imports.append(match.group(1))
        
        # Match from imports
        for match in re.finditer(r'^from\s+([^\s]+)', code, re.MULTILINE):
            imports.append(match.group(1))
        
        return list(set(imports))
    
    def install_missing_packages(self, imports: List[str]) -> bool:
        """Install missing packages from imports"""
        installed_packages = []
        
        for imp in imports:
            # Skip standard library and local imports
            if (imp.startswith('.') or 
                imp in ['os', 'sys', 'time', 'json', 're', 'pathlib', 'datetime', 'typing', 
                       'subprocess', 'ast', 'logging', 'threading', 'queue', 'socket',
                       'http', 'urllib', 'sqlite3', 'csv', 'math', 'random', 'collections',
                       'itertools', 'functools', 'operator', 'string', 'io', 'textwrap']):
                continue
            
            # Convert import to package name
            package_name = imp.split('.')[0]
            
            # Check if already installed
            try:
                __import__(package_name)
                continue
            except ImportError:
                pass
            
            # Install package
            try:
                logger.info(f"Installing missing package: {package_name}")
                result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", package_name],
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    installed_packages.append(package_name)
                    logger.info(f"Successfully installed {package_name}")
                    
                    # Add to requirements.txt
                    self._add_to_requirements(package_name)
                else:
                    logger.error(f"Failed to install {package_name}: {result.stderr}")
                    
            except Exception as e:
                logger.error(f"Error installing {package_name}: {e}")
        
        return len(installed_packages) > 0
    
    def _add_to_requirements(self, package_name: str):
        """Add package to requirements.txt"""
        try:
            if self.requirements_file.exists():
                with open(self.requirements_file, 'r') as f:
                    requirements = f.read().splitlines()
            else:
                requirements = []
            
            # Add package if not already present
            if package_name not in requirements:
                requirements.append(package_name)
                
                with open(self.requirements_file, 'w') as f:
                    f.write('\n'.join(sorted(requirements)) + '\n')
                
                logger.info(f"Added {package_name} to requirements.txt")
                
        except Exception as e:
            logger.error(f"Error updating requirements.txt: {e}")
    
    def validate_syntax(self, code: str) -> bool:
        """Validate Python syntax using ast module"""
        try:
            ast.parse(code)
            return True
        except SyntaxError as e:
            logger.error(f"Syntax error in generated code: {e}")
            return False
    
    def save_module(self, code: str, module_name: str, location: Path) -> Path:
        """Save generated module to disk"""
        location.mkdir(parents=True, exist_ok=True)
        module_path = location / f"{module_name}.py"
        
        with open(module_path, 'w') as f:
            f.write(code)
        
        logger.info(f"Saved module to {module_path}")
        return module_path
    
    def add_to_main_py(self, module_name: str, location: Path):
        """Add import to main.py"""
        try:
            # Calculate relative import path
            relative_path = location.relative_to(self.jarvis_root)
            import_statement = f"from {str(relative_path).replace('/', '.')}.{module_name} import *"
            
            with open(self.main_py, 'r') as f:
                main_content = f.read()
            
            # Add import after existing imports
            if import_statement not in main_content:
                lines = main_content.split('\n')
                
                # Find last import line
                last_import_idx = -1
                for i, line in enumerate(lines):
                    if line.startswith(('import ', 'from ')):
                        last_import_idx = i
                
                if last_import_idx >= 0:
                    lines.insert(last_import_idx + 1, import_statement)
                    lines.insert(last_import_idx + 2, '')
                else:
                    lines.insert(0, import_statement)
                    lines.insert(1, '')
                
                with open(self.main_py, 'w') as f:
                    f.write('\n'.join(lines))
                
                logger.info(f"Added import to main.py: {import_statement}")
                
        except Exception as e:
            logger.error(f"Error adding to main.py: {e}")
    
    def update_capabilities(self, module_name: str, request: str, location: Path):
        """Update capabilities.json with new feature"""
        try:
            with open(self.capabilities_file, 'r') as f:
                capabilities = json.load(f)
            
            # Generate capability data
            cap_name = module_name.replace('_', '')
            capabilities[cap_name] = {
                "name": module_name.replace('_', ' ').title(),
                "description": f"Auto-generated feature: {request}",
                "module": f"{location.relative_to(self.jarvis_root).as_posix().replace('/', '.')}.{module_name}",
                "triggers": [module_name.replace('_', ' '), request.split()[0].lower()],
                "auto_generated": True,
                "created_at": datetime.now().isoformat()
            }
            
            with open(self.capabilities_file, 'w') as f:
                json.dump(capabilities, f, indent=2)
            
            logger.info(f"Updated capabilities.json with {module_name}")
            
        except Exception as e:
            logger.error(f"Error updating capabilities: {e}")
    
    def test_module_import(self, module_path: Path) -> bool:
        """Test if new module can be imported"""
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("test_module", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            logger.info(f"Successfully imported {module_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to import {module_path}: {e}")
            return False
    
    def log_feature_built(self, module_name: str, request: str, success: bool):
        """Log built feature to features_built.log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        status = "SUCCESS" if success else "FAILED"
        
        log_entry = f"{timestamp} | {status} | {module_name} | {request}\n"
        
        with open(self.features_log, 'a') as f:
            f.write(log_entry)
        
        if success:
            self.features_built_count += 1
    
    def check_existing_feature(self, request: str) -> Optional[str]:
        """Check if feature was already built"""
        if not self.features_log.exists():
            return None
        
        try:
            with open(self.features_log, 'r') as f:
                for line in f:
                    if request.lower() in line.lower() and "SUCCESS" in line:
                        # Extract module name from log
                        parts = line.split('|')
                        if len(parts) >= 3:
                            return parts[2].strip()
        except:
            pass
        
        return None
    
    def build_feature(self, request: str) -> Tuple[bool, str]:
        """Main method to build a new feature"""
        logger.info(f"Starting feature build for: {request}")
        
        # Check if feature already exists
        existing_module = self.check_existing_feature(request)
        if existing_module:
            logger.info(f"Feature already exists: {existing_module}")
            return True, f"Sir, I already have the capability for '{request}'. It's available as {existing_module}."
        
        # Analyze complexity
        complexity = self.analyze_request_complexity(request)
        estimated_time = self.estimate_build_time(complexity)
        
        # Generate module name and location
        module_name = self.generate_module_name(request)
        location = self.determine_best_location(request)
        
        # Generate code (retry up to 3 times)
        for attempt in range(3):
            logger.info(f"Generating code (attempt {attempt + 1}/3)")
            
            code = self.call_ollama_for_code(request, module_name, location)
            if not code:
                continue
            
            # Validate syntax
            if not self.validate_syntax(code):
                logger.warning(f"Syntax error on attempt {attempt + 1}")
                continue
            
            # Extract and install dependencies
            imports = self.extract_imports(code)
            if imports:
                logger.info(f"Found {len(imports)} imports, installing missing packages...")
                self.install_missing_packages(imports)
            
            # Save module
            module_path = self.save_module(code, module_name, location)
            
            # Test import
            if self.test_module_import(module_path):
                # Update integration files
                self.add_to_main_py(module_name, location)
                self.update_capabilities(module_name, request, location)
                
                # Log success
                self.log_feature_built(module_name, request, True)
                
                # Check milestone
                if self.features_built_count % 5 == 0:
                    milestone_msg = f" Sir, I have expanded my capabilities {self.features_built_count} times."
                else:
                    milestone_msg = ""
                
                return True, f"Sir, new capability '{module_name.replace('_', ' ').title()}' is now online. You can use it by saying '{module_name.replace('_', ' ')}'.{milestone_msg}"
            
            else:
                logger.warning(f"Import test failed on attempt {attempt + 1}")
                # Clean up failed module
                try:
                    module_path.unlink()
                except:
                    pass
        
        # All attempts failed
        self.log_feature_built(module_name, request, False)
        return False, f"Sir, I encountered technical difficulties while building the '{request}' feature. The self-healer will investigate the issue."
    
    def get_build_statistics(self) -> Dict:
        """Get feature building statistics"""
        return {
            "total_features_built": self.features_built_count,
            "capabilities_file": str(self.capabilities_file),
            "features_log": str(self.features_log),
            "last_updated": datetime.now().isoformat()
        }

# Global instance
feature_builder = FeatureBuilder()

def check_capability_and_build(command: str) -> Tuple[bool, str]:
    """Check if capability exists, trigger build if not"""
    if feature_builder.check_capability(command):
        return True, "Capability exists"
    
    # Request permission to build
    complexity = feature_builder.analyze_request_complexity(command)
    estimated_time = feature_builder.estimate_build_time(complexity)
    
    return False, f"Sir, I don't have this capability yet. I can build it in approximately {estimated_time} minutes. Shall I proceed?"

def build_feature_from_request(request: str) -> Tuple[bool, str]:
    """Build a new feature from owner request"""
    return feature_builder.build_feature(request)
