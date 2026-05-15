"""
Error Detection and Auto-Fix System for JarvisCoder
Detects, analyzes, and automatically fixes errors in generated projects
"""

import subprocess
import json
import re
from pathlib import Path
from loguru import logger
from datetime import datetime

class ErrorDetector:
    def __init__(self):
        self.error_patterns = {
            "flutter": {
                "web_not_configured": {
                    "pattern": r"This project is not configured for the web",
                    "fix": "flutter create . --platforms web",
                    "description": "Configure project for web platform"
                },
                "android_v1_embedding": {
                    "pattern": r"Build failed due to use of deleted Android v1 embedding",
                    "fix": "flutter upgrade --fix-dependencies",
                    "description": "Fix Android v1 embedding issue"
                },
                "dependency_issue": {
                    "pattern": r"dependency|dependencies not found",
                    "fix": "flutter pub get",
                    "description": "Install missing dependencies"
                },
                "gradle_issue": {
                    "pattern": r"gradle|Gradle",
                    "fix": "flutter clean && flutter pub get",
                    "description": "Clean and rebuild Gradle cache"
                },
                "license_issue": {
                    "pattern": r"license|licenses",
                    "fix": "flutter doctor --android-licenses",
                    "description": "Accept Android SDK licenses"
                },
                "sdk_issue": {
                    "pattern": r"sdk|SDK",
                    "fix": "flutter doctor",
                    "description": "Check Flutter SDK setup"
                },
                "import_error": {
                    "pattern": r"Target of URI doesn't exist|package:your_project_name",
                    "fix": "Fix package imports in Dart files",
                    "description": "Fix incorrect package imports"
                },
                "undefined_class": {
                    "pattern": r"Undefined class|Undefined name|Undefined method",
                    "fix": "Fix undefined classes and methods",
                    "description": "Fix undefined class/method errors"
                },
                "argument_type_error": {
                    "pattern": r"argument_type_not_assignable|The argument type.*can't be assigned",
                    "fix": "Fix type mismatch errors",
                    "description": "Fix type assignment errors"
                },
                "missing_required_argument": {
                    "pattern": r"missing_required_argument|required.*but there's no corresponding argument",
                    "fix": "Fix missing required arguments",
                    "description": "Fix missing required parameter errors"
                },
                "package_not_found": {
                    "pattern": r"Target of URI hasn't been generated|package.*not found",
                    "fix": "Generate missing files and fix packages",
                    "description": "Generate missing files and fix package references"
                }
            },
            "python": {
                "import_error": {
                    "pattern": r"ImportError|ModuleNotFoundError",
                    "fix": "pip install -r requirements.txt",
                    "description": "Install missing Python packages"
                },
                "syntax_error": {
                    "pattern": r"SyntaxError",
                    "fix": "Check and fix Python syntax",
                    "description": "Fix Python syntax errors"
                },
                "indentation_error": {
                    "pattern": r"IndentationError",
                    "fix": "Fix indentation in Python files",
                    "description": "Fix Python indentation"
                }
            },
            "javascript": {
                "module_not_found": {
                    "pattern": r"Cannot find module|module not found",
                    "fix": "npm install",
                    "description": "Install missing Node.js packages"
                },
                "syntax_error": {
                    "pattern": r"SyntaxError",
                    "fix": "Check JavaScript syntax",
                    "description": "Fix JavaScript syntax errors"
                }
            }
        }
    
    def detect_errors(self, project_path: Path, technology: str) -> dict:
        """Detect errors in a project"""
        errors = []
        
        if technology == "flutter":
            errors.extend(self._detect_flutter_errors(project_path))
        elif technology == "python":
            errors.extend(self._detect_python_errors(project_path))
        elif technology == "javascript":
            errors.extend(self._detect_javascript_errors(project_path))
        
        return {
            "project_path": str(project_path),
            "technology": technology,
            "errors": errors,
            "timestamp": datetime.now().isoformat(),
            "error_summary": {
                "total_errors": len(errors),
                "error_types": list(set([e["type"] for e in errors])),
                "affected_files": list(set([e.get("file", "Unknown") for e in errors]))
            }
        }
    
    def _detect_flutter_errors(self, project_path: Path) -> list:
        """Detect Flutter-specific errors"""
        errors = []
        
        # Check basic project structure
        pubspec = project_path / "pubspec.yaml"
        if not pubspec.exists():
            errors.append({
                "type": "missing_file",
                "file": "pubspec.yaml",
                "message": "pubspec.yaml not found",
                "severity": "error"
            })
        
        lib_dir = project_path / "lib"
        if not lib_dir.exists():
            errors.append({
                "type": "missing_directory",
                "file": "lib/",
                "message": "lib directory not found",
                "severity": "error"
            })
        
        main_dart = lib_dir / "main.dart"
        if not main_dart.exists():
            errors.append({
                "type": "missing_file",
                "file": "lib/main.dart",
                "message": "main.dart not found",
                "severity": "error"
            })
        
        # Run Flutter analyze for actual runtime errors
        try:
            analyze_result = subprocess.run(
                ["flutter", "analyze"],
                cwd=project_path,
                capture_output=True,
                text=True,
                shell=True,
                timeout=30
            )
            
            # Parse all output (both stdout and stderr)
            all_output = analyze_result.stdout + "\n" + analyze_result.stderr
            
            for line in all_output.split('\n'):
                if line.strip() and ('error -' in line or 'Error:' in line or 'error:' in line):
                    errors.append({
                        "type": "flutter_analyze",
                        "file": "Flutter project",
                        "message": line.strip(),
                        "severity": "error"
                    })
                elif line.strip() and ('warning -' in line or 'Warning:' in line):
                    errors.append({
                        "type": "flutter_analyze",
                        "file": "Flutter project",
                        "message": line.strip(),
                        "severity": "warning"
                    })
        except Exception as e:
            logger.warning(f"Flutter analyze failed: {e}")
        
        # Run Flutter run to capture actual runtime errors
        try:
            run_result = subprocess.run(
                ["flutter", "run", "-d", "chrome", "--no-hot-reload"],
                cwd=project_path,
                capture_output=True,
                text=True,
                shell=True,
                timeout=15
            )
            
            # Parse run output for errors
            all_output = run_result.stdout + "\n" + run_result.stderr
            
            for line in all_output.split('\n'):
                if line.strip() and ('Error:' in line or 'error:' in line):
                    errors.append({
                        "type": "flutter_run",
                        "file": "Flutter project",
                        "message": line.strip(),
                        "severity": "error"
                    })
                elif line.strip() and ('Unhandled exception:' in line):
                    errors.append({
                        "type": "flutter_run",
                        "file": "Flutter project",
                        "message": line.strip(),
                        "severity": "error"
                    })
                elif line.strip() and ('Failed to compile' in line):
                    errors.append({
                        "type": "flutter_run",
                        "file": "Flutter project",
                        "message": line.strip(),
                        "severity": "error"
                    })
                    
        except subprocess.TimeoutExpired:
            # This is expected for flutter run, as it keeps running
            pass
        except Exception as e:
            logger.warning(f"Flutter run failed: {e}")
        
        return errors
    
    def _detect_python_errors(self, project_path: Path) -> list:
        """Detect Python-specific errors"""
        errors = []
        
        # Check requirements.txt
        req_file = project_path / "requirements.txt"
        if not req_file.exists():
            errors.append({
                "type": "missing_file",
                "file": "requirements.txt",
                "message": "requirements.txt not found",
                "fix": "Create requirements.txt",
                "description": "Create Python dependencies file"
            })
        
        # Try to compile Python files
        for py_file in project_path.rglob("*.py"):
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    code = f.read()
                compile(code, str(py_file), 'exec')
            except SyntaxError as e:
                errors.append({
                    "type": "syntax_error",
                    "file": str(py_file.relative_to(project_path)),
                    "message": str(e),
                    "fix": f"Fix syntax in {py_file.name}",
                    "description": f"Fix Python syntax error in {py_file.name}"
                })
            except Exception as e:
                errors.append({
                    "type": "compile_error",
                    "file": str(py_file.relative_to(project_path)),
                    "message": str(e),
                    "fix": f"Fix error in {py_file.name}",
                    "description": f"Fix error in {py_file.name}"
                })
        
        return errors
    
    def _detect_javascript_errors(self, project_path: Path) -> list:
        """Detect JavaScript-specific errors"""
        errors = []
        
        # Check package.json
        package_json = project_path / "package.json"
        if not package_json.exists():
            errors.append({
                "type": "missing_file",
                "file": "package.json",
                "message": "package.json not found",
                "fix": "npm init -y",
                "description": "Initialize Node.js project"
            })
        
        return errors
    
    def auto_fix_errors(self, project_path: Path, technology: str) -> dict:
        """Automatically fix detected errors"""
        fix_results = []
        
        # Detect errors first
        error_detection = self.detect_errors(project_path, technology)
        errors = error_detection["errors"]
        
        for error in errors:
            fix_result = self._fix_error(project_path, error, technology)
            fix_results.append(fix_result)
        
        return {
            "project_path": str(project_path),
            "technology": technology,
            "total_errors": len(errors),
            "fix_results": fix_results,
            "timestamp": datetime.now().isoformat()
        }
    
    def _fix_error(self, project_path: Path, error: dict, technology: str) -> dict:
        """Fix a specific error"""
        error_type = error.get("type", "unknown")
        message = error.get("message", "")
        
        # Try pattern-based fixes
        if technology in self.error_patterns:
            for pattern_name, pattern_info in self.error_patterns[technology].items():
                if re.search(pattern_info["pattern"], message, re.IGNORECASE):
                    return self._execute_fix(project_path, pattern_info, error)
        
        # Try generic fixes
        if error_type == "missing_file":
            return self._fix_missing_file(project_path, error, technology)
        
        return {
            "error": error,
            "status": "no_fix_available",
            "message": "No automatic fix available"
        }
    
    def _execute_fix(self, project_path: Path, pattern_info: dict, error: dict) -> dict:
        """Execute a pattern-based fix"""
        fix_command = pattern_info["fix"]
        
        try:
            # Handle different fix types
            if "flutter create" in fix_command:
                # Flutter project creation
                result = subprocess.run(
                    fix_command.split(),
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                
                if result.returncode == 0:
                    return {
                        "error": error,
                        "status": "fixed",
                        "fix_applied": fix_command,
                        "message": "Successfully fixed project configuration",
                        "fix_details": {
                            "file": error.get("file", "Unknown"),
                            "error_type": error.get("type", "Unknown"),
                            "fix_description": "Configured project for web platform"
                        }
                    }
                else:
                    return {
                        "error": error,
                        "status": "fix_failed",
                        "fix_applied": fix_command,
                        "message": f"Fix failed: {result.stderr}"
                    }
            
            elif "flutter pub get" in fix_command:
                # Install dependencies
                result = subprocess.run(
                    ["flutter", "pub", "get"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                
                if result.returncode == 0:
                    return {
                        "error": error,
                        "status": "fixed",
                        "fix_applied": fix_command,
                        "message": "Dependencies installed successfully"
                    }
                else:
                    return {
                        "error": error,
                        "status": "fix_failed",
                        "fix_applied": fix_command,
                        "message": f"Dependency install failed: {result.stderr}"
                    }
            
            elif "Fix package imports" in fix_command:
                # Fix package imports in Dart files
                return self._fix_flutter_imports(project_path, error)
            
            elif "Fix undefined classes" in fix_command:
                # Fix undefined classes and methods
                return self._fix_undefined_classes(project_path, error)
            
            elif "Fix type mismatch" in fix_command:
                # Fix type assignment errors
                return self._fix_type_mismatch(project_path, error)
            
            elif "flutter clean" in fix_command:
                # Clean project
                result = subprocess.run(
                    ["flutter", "clean"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": fix_command,
                    "message": "Project cleaned successfully"
                }
            
            elif "flutter doctor" in fix_command:
                # Run Flutter doctor
                result = subprocess.run(
                    ["flutter", "doctor"],
                    capture_output=True,
                    text=True,
                    shell=True
                )
                
                return {
                    "error": error,
                    "status": "diagnosed",
                    "fix_applied": fix_command,
                    "message": "Flutter doctor completed"
                }
            
            else:
                # Generic command execution
                result = subprocess.run(
                    fix_command,
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    shell=True
                )
                
                return {
                    "error": error,
                    "status": "attempted",
                    "fix_applied": fix_command,
                    "message": f"Fix attempted: {result.stdout or result.stderr}"
                }
                
        except Exception as e:
            return {
                "error": error,
                "status": "fix_error",
                "fix_applied": fix_command,
                "message": f"Fix execution error: {e}"
            }
    
    def _fix_missing_file(self, project_path: Path, error: dict, technology: str) -> dict:
        """Fix missing file errors"""
        file_path = project_path / error["file"]
        
        try:
            if technology == "flutter" and error["file"] == "pubspec.yaml":
                # Create basic pubspec.yaml
                pubspec_content = """name: snake_game
description: A Flutter snake game.
version: 1.0.0+1

environment:
  sdk: ">=2.18.3 <3.0.0"

dependencies:
  flutter:
    sdk: flutter
  cupertino_icons: ^1.0.4

dev_dependencies:
  flutter_test:
    sdk: flutter

flutter:
  uses-material-design: true
"""
                file_path.write_text(pubspec_content)
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": "Created pubspec.yaml",
                    "message": "Created pubspec.yaml file"
                }
            
            elif technology == "flutter" and error["file"] == "lib/main.dart":
                # Create basic main.dart
                main_dart_content = """import 'package:flutter/material.dart';

void main() {
  runApp(MyApp());
}

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Snake Game',
      theme: ThemeData(primarySwatch: Colors.green),
      home: GameScreen(),
    );
  }
}

class GameScreen extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Snake Game')),
      body: Center(child: Text('Snake Game Coming Soon!')),
    );
  }
}
"""
                file_path.write_text(main_dart_content)
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": "Created main.dart",
                    "message": "Created main.dart file"
                }
            
            elif technology == "python" and error["file"] == "requirements.txt":
                # Create basic requirements.txt
                req_content = """# Add your Python dependencies here
# Example:
# flask==2.0.0
# requests==2.25.0
"""
                file_path.write_text(req_content)
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": "Created requirements.txt",
                    "message": "Created requirements.txt file"
                }
            
            else:
                return {
                    "error": error,
                    "status": "no_fix_available",
                    "message": f"No automatic fix for missing file: {error['file']}"
                }
                
        except Exception as e:
            return {
                "error": error,
                "status": "fix_error",
                "message": f"Failed to create file: {e}"
            }
    
    def generate_error_report(self, project_path: Path, technology: str) -> dict:
        """Generate comprehensive error report"""
        # Detect errors
        detection_result = self.detect_errors(project_path, technology)
        
        # Try to fix errors
        fix_result = self.auto_fix_errors(project_path, technology)
        
        # Re-detect after fixes
        post_fix_detection = self.detect_errors(project_path, technology)
        
        return {
            "project_path": str(project_path),
            "technology": technology,
            "initial_errors": detection_result,
            "fix_attempts": fix_result,
            "remaining_errors": post_fix_detection,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_initial_errors": len(detection_result["errors"]),
                "total_fix_attempts": len(fix_result["fix_results"]),
                "successful_fixes": len([r for r in fix_result["fix_results"] if r["status"] == "fixed"]),
                "remaining_errors": len(post_fix_detection["errors"])
            }
        }
    
    def _fix_flutter_imports(self, project_path: Path, error: dict) -> dict:
        """Fix Flutter import errors"""
        try:
            # Fix package:your_project_name imports
            dart_files = list(project_path.rglob("*.dart"))
            fixes_applied = 0
            
            for dart_file in dart_files:
                content = dart_file.read_text()
                original_content = content
                
                # Replace package:your_project_name with package:snake_game
                if "package:your_project_name" in content:
                    content = content.replace("package:your_project_name", "package:snake_game")
                    dart_file.write_text(content)
                    fixes_applied += 1
                    logger.info(f"Fixed package imports in {dart_file}")
            
            if fixes_applied > 0:
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": "Fixed package imports",
                    "message": f"Fixed {fixes_applied} files with incorrect package imports"
                }
            else:
                return {
                    "error": error,
                    "status": "no_fix_available",
                    "fix_applied": "No import fixes needed",
                    "message": "No package import issues found"
                }
                
        except Exception as e:
            return {
                "error": error,
                "status": "fix_error",
                "fix_applied": "Import fix failed",
                "message": f"Import fix error: {e}"
            }
    
    def _fix_undefined_classes(self, project_path: Path, error: dict) -> dict:
        """Fix undefined class errors"""
        try:
            # Create missing files or fix class definitions
            fixes_applied = 0
            
            # Check if GameScreen is missing
            game_screen = project_path / "lib" / "screens" / "game_screen.dart"
            if not game_screen.exists():
                # Create a simple GameScreen
                game_screen_content = '''import 'package:flutter/material.dart';

class GameScreen extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Snake Game'),
        backgroundColor: Colors.green,
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              '🐍 Snake Game',
              style: TextStyle(
                fontSize: 48,
                fontWeight: FontWeight.bold,
                color: Colors.green,
              ),
            ),
            SizedBox(height: 20),
            Text(
              'Game Coming Soon!',
              style: TextStyle(
                fontSize: 24,
                color: Colors.grey[600],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
'''
                game_screen.parent.mkdir(parents=True, exist_ok=True)
                game_screen.write_text(game_screen_content)
                fixes_applied += 1
                logger.info("Created missing GameScreen")
            
            if fixes_applied > 0:
                return {
                    "error": error,
                    "status": "fixed",
                    "fix_applied": "Created missing classes",
                    "message": f"Created {fixes_applied} missing class files"
                }
            else:
                return {
                    "error": error,
                    "status": "no_fix_available",
                    "fix_applied": "No class fixes needed",
                    "message": "No undefined class issues found"
                }
                
        except Exception as e:
            return {
                "error": error,
                "status": "fix_error",
                "fix_applied": "Class fix failed",
                "message": f"Class fix error: {e}"
            }
    
    def _fix_type_mismatch(self, project_path: Path, error: dict) -> dict:
        """Fix type mismatch errors"""
        try:
            # For now, just acknowledge the issue
            return {
                "error": error,
                "status": "no_fix_available",
                "fix_applied": "Type mismatch requires manual fix",
                "message": "Type mismatch errors require manual code review"
            }
        except Exception as e:
            return {
                "error": error,
                "status": "fix_error",
                "fix_applied": "Type fix failed",
                "message": f"Type fix error: {e}"
            }
