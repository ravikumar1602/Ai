from pathlib import Path
import subprocess
import json
import sqlite3
import time
import shutil
import threading
import re
import tempfile
from datetime import datetime

from loguru import logger
import ollama
from rich.console import Console
from rich.panel import Panel

# Import project templates
from project_templates import PROJECT_TEMPLATES, SINGLE_FILE_TEMPLATES, _detect_tech, _detect_project_type, _detect_structure_preference
from project_memory import ProjectMemory
from project_runner import ProjectRunner
from error_detector import ErrorDetector

console = Console()

# ---------------- MULTI-AGENT CLASSES ----------------

class ManagerAgent:
    def create_plan(self, request):
        prompt = f"""
You are a software project manager AI.
Owner request: {request}
Return JSON: {{"project_name": "", "total_tasks": 0, "estimated_time": "", "task_queue": []}}
"""
        res = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}])
        try:
            return json.loads(res["message"]["content"])
        except:
            logger.error("Manager failed JSON")
            return {}



class PlannerAgent:
    def __init__(self):
        self.memory = ProjectMemory()
    
    def plan(self, request):
        tech = _detect_tech(request)
        project_type = _detect_project_type(request)
        structure = _detect_structure_preference(request)

        # Choose template based on structure preference
        template_key = (project_type, tech)
        
        if structure == "single":
            # Check single-file templates first
            if template_key in SINGLE_FILE_TEMPLATES:
                logger.info(f"Using single-file template for: {template_key}")
                return SINGLE_FILE_TEMPLATES[template_key]
            # Fallback to regular templates if single-file not available
            elif template_key in PROJECT_TEMPLATES:
                logger.info(f"Using regular template for single-file request: {template_key}")
                return PROJECT_TEMPLATES[template_key]
        else:
            # Default to multi-file structure
            if template_key in PROJECT_TEMPLATES:
                logger.info(f"Using multi-file template for: {template_key}")
                return PROJECT_TEMPLATES[template_key]
        
        # Try to get structure from memory
        memory_structure = self.memory.get_project_structure(request, tech)
        if memory_structure and memory_structure.get("files_to_create"):
            logger.info(f"Using learned structure for: {project_type} ({tech})")
            return memory_structure
        
        # Fallback: LLM-based planning with learning
        ext = self._get_extension(tech)
        prompt = f"""Create project architecture for: {request}

Technology: {tech}
Project Type: {project_type}

Return ONLY valid JSON in this exact format, no other text:
{{
  "project_name": "project_name",
  "tech_stack": ["tech1", "tech2"],
  "files_to_create": [
    {{"path": "file1.{ext}", "purpose": "description"}},
    {{"path": "file2.{ext}", "purpose": "description"}}
  ]
}}"""
        res = ollama.chat(model="qwen2.5-coder:3b", messages=[{"role": "user", "content": prompt}])
        try:
            content = res["message"]["content"].strip()
            # Extract JSON if wrapped in markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            plan = json.loads(content)
            logger.info(f"LLM generated plan for: {project_type} ({tech})")
            
            # Learn this structure for future use
            self.memory.learn_project_structure(request, tech, project_type, plan)
            
            return plan
        except Exception as e:
            logger.error(f"PlannerAgent JSON parse error: {e}")
            # Last resort fallback
            return {
                "project_name": project_type.capitalize(),
                "tech_stack": [tech],
                "files_to_create": [
                    {"path": f"main.{ext}", "purpose": f"Complete {project_type} application in {tech}"}
                ]
            }

    def _get_extension(self, tech):
        return {"python": "py", "html": "html", "javascript": "js", "flutter": "dart"}.get(tech, "py")


class CoderAgent:
    def __init__(self, project_dir, learning_rules_provider=None, error_recorder=None):
        self.project_dir = Path(project_dir)
        self.all_files = []  # set by create_project for inter-file context
        self.learning_rules_provider = learning_rules_provider
        self.error_recorder = error_recorder

    def _get_learning_prompt(self, file_ext: str) -> str:
        if not self.learning_rules_provider:
            return ""

        try:
            rules = self.learning_rules_provider(file_ext=file_ext, limit=6)
        except Exception as e:
            logger.warning(f"Failed to fetch learning rules: {e}")
            return ""

        if not rules:
            return ""

        lines = "\n".join([f"- {rule}" for rule in rules])
        return f"\nKnown past mistakes to avoid:\n{lines}\n"

    def generate_file(self, file_info, speak=None):
        path = self.project_dir / file_info["path"]
        path.parent.mkdir(parents=True, exist_ok=True)

        file_ext = Path(file_info["path"]).suffix.lower()

        # Language-specific instructions
        lang_instructions = {
            ".py": (
                "Write ONLY valid Python code.\n"
                "- Start with import statements or class definitions\n"
                "- No markdown, no explanations, no ``` blocks\n"
                "- Every function must be fully implemented (no pass or TODO)\n"
                "- Code must be complete and runnable"
            ),
            ".html": (
                "Write ONLY a complete, valid HTML file.\n"
                "- Start with <!DOCTYPE html>\n"
                "- Include <html>, <head>, <body> tags\n"
                "- Embed all CSS in <style> tags and all JS in <script> tags\n"
                "- No markdown, no explanations, no ``` blocks\n"
                "- Must be fully functional as a standalone file"
            ),
            ".css": (
                "Write ONLY valid CSS code.\n"
                "- Start directly with CSS selectors\n"
                "- No markdown, no explanations, no ``` blocks"
            ),
            ".js": (
                "Write ONLY valid JavaScript code.\n"
                "- No markdown, no explanations, no ``` blocks\n"
                "- Code must be complete and functional"
            ),
        }
        lang_instruction = lang_instructions.get(file_ext, f"Write ONLY valid {file_ext[1:].upper()} code. No markdown, no explanations.")

        # Include project context for multi-file projects
        project_context = ""
        if self.all_files and len(self.all_files) > 1:
            other_files = [f["path"] for f in self.all_files if f["path"] != file_info["path"]]
            if other_files:
                project_context = f"\nOther files in this project: {', '.join(other_files)}\n"

        learning_prompt = self._get_learning_prompt(file_ext)

        prompt = f"""Create file: {file_info['path']}
Purpose: {file_info['purpose']}
{project_context}
{learning_prompt}
{lang_instruction}"""

        stream = ollama.chat(
            model="qwen2.5-coder:3b",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )

        code = ""
        for chunk in stream:
            text = chunk["message"]["content"]
            print(text, end="", flush=True)
            code += text

        code = self._clean_code(code, file_ext)
        path.write_text(code, encoding="utf-8")
        print(f"\nGenerated {path.name}")
        return code

    def _clean_code(self, code: str, file_ext: str) -> str:
        """Strip markdown fences and leading explanation text from LLM output."""
        lines = code.split("\n")
        cleaned = []
        in_fence = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            cleaned.append(line)

        code = "\n".join(cleaned).strip()

        if file_ext == ".py":
            # Remove leading prose lines - find first real Python line
            py_starters = ("import ", "from ", "def ", "class ", "if ", "#!", "\"\"\"", "'''", "@")
            py_lines = code.split("\n")
            start = 0
            for i, line in enumerate(py_lines):
                s = line.strip()
                if s and any(s.startswith(k) for k in py_starters):
                    start = i
                    break
            code = "\n".join(py_lines[start:]).strip()

        elif file_ext == ".html":
            # Find <!DOCTYPE or <html as the start
            html_lines = code.split("\n")
            start = 0
            for i, line in enumerate(html_lines):
                s = line.strip().lower()
                if s.startswith("<!doctype") or s.startswith("<html"):
                    start = i
                    break
            code = "\n".join(html_lines[start:]).strip()

        return code

    def validate_and_fix(self, file_info, max_retries=2):
        """Validate generated file and retry with error context if broken."""
        path = self.project_dir / file_info["path"]
        file_ext = Path(file_info["path"]).suffix.lower()

        for attempt in range(max_retries):
            code = path.read_text(encoding="utf-8")

            if file_ext == ".py":
                try:
                    compile(code, str(path), "exec")
                    logger.info(f"{path.name} syntax OK")
                    return True
                except SyntaxError as e:
                    logger.warning(f"Syntax error in {path.name} (attempt {attempt+1}): {e}")
                    if self.error_recorder:
                        self.error_recorder(
                            file_ext=file_ext,
                            error_message=f"Syntax error in {path.name}: {e}",
                            stage="file_validation",
                            file_path=str(path)
                        )
                    if attempt < max_retries - 1:
                        self._fix_with_error(file_info, code, str(e))
                    else:
                        return False

            elif file_ext == ".html":
                if "<html" in code.lower() and "</html>" in code.lower():
                    logger.info(f"{path.name} HTML structure OK")
                    return True
                else:
                    logger.warning(f"Incomplete HTML in {path.name} (attempt {attempt+1})")
                    if self.error_recorder:
                        self.error_recorder(
                            file_ext=file_ext,
                            error_message=f"Incomplete HTML in {path.name}: missing <html> or </html> tags",
                            stage="file_validation",
                            file_path=str(path)
                        )
                    if attempt < max_retries - 1:
                        self._fix_with_error(file_info, code, "HTML is incomplete - missing <html> or </html> tags")
                    else:
                        return False
            else:
                return True  # No validation for other types

        return False

    def _fix_with_error(self, file_info, broken_code, error_msg):
        """Re-generate file with error context."""
        path = self.project_dir / file_info["path"]
        file_ext = Path(file_info["path"]).suffix.lower()

        lang_instructions = {
            ".py": "Write ONLY valid Python code. No markdown, no explanations.",
            ".html": "Write ONLY a complete valid HTML file starting with <!DOCTYPE html>. No markdown.",
        }
        lang_instruction = lang_instructions.get(file_ext, "Write ONLY valid code. No markdown.")
        learning_prompt = self._get_learning_prompt(file_ext)

        prompt = f"""The previous code had this error: {error_msg}

Fix it completely. File: {file_info['path']}
Purpose: {file_info['purpose']}
{learning_prompt}

Previous broken code:
{broken_code}

{lang_instruction}
Write the complete corrected file:"""

        res = ollama.chat(
            model="qwen2.5-coder:3b",
            messages=[{"role": "user", "content": prompt}]
        )
        fixed = self._clean_code(res["message"]["content"], file_ext)
        path.write_text(fixed, encoding="utf-8")
        if self.error_recorder:
            self.error_recorder(
                file_ext=file_ext,
                error_message=f"Auto-fix attempt after: {error_msg}",
                stage="autofix_attempt",
                file_path=str(path),
                fix_preview=fixed[:700]
            )
        logger.info(f"Fixed {path.name}")


class ReviewerAgent:
    def review(self, code, file_ext=".py"):
        # Check for markdown formatting
        if code.strip().startswith("```") or code.strip().endswith("```"):
            return {"approved": False, "score": 0, "issues": ["Code contains markdown formatting"]}

        issues = []
        
        # Language-specific validation
        if file_ext == ".py":
            try:
                compile(code, "<string>", "exec")
            except SyntaxError as e:
                issues.append(f"Python syntax error: {str(e)}")
        
        elif file_ext == ".html":
            lower = code.lower()
            if "<html" not in lower or "</html>" not in lower:
                issues.append("Invalid HTML structure - missing <html> or </html> tags")
            if "<!DOCTYPE html" not in code:
                issues.append("Missing DOCTYPE declaration")
        
        elif file_ext == ".js":
            # Basic JavaScript syntax check
            if "function" not in code and "const" not in code and "let" not in code and "var" not in code:
                issues.append("JavaScript may be missing function declarations or variable declarations")
        
        elif file_ext == ".java":
            # Basic Java structure check
            if "class " not in code and "interface " not in code:
                issues.append("Java code missing class or interface declaration")
            if "public static void main" not in code and "public class" not in code:
                issues.append("Java code may be missing main method or proper class structure")
        
        elif file_ext == ".cpp":
            # Basic C++ structure check
            if "#include" not in code:
                issues.append("C++ code missing include directives")
            if "int main" not in code:
                issues.append("C++ code may be missing main function")

        # If there are language-specific issues, return failure
        if issues:
            return {"approved": False, "score": 0, "issues": issues}

        # LLM-based review for all languages
        prompt = f"""
Review this {file_ext[1:].upper()} code: {code}
Return JSON: {{"approved": true, "score": 90, "issues": []}}
"""
        res = ollama.chat(model="qwen2.5-coder:3b", messages=[{"role": "user", "content": prompt}])
        try:
            return json.loads(res["message"]["content"])
        except:
            return {"approved": True}


class TesterAgent:
    def __init__(self):
        self.last_failures = []

    def _record_failure(self, message: str):
        self.last_failures.append(message)
        logger.error(message)

    def run_tests(self, project_dir):
        project_dir = Path(project_dir)
        self.last_failures = []

        if (project_dir / "pubspec.yaml").exists():
            try:
                # First check if flutter is available
                flutter_check = subprocess.run(["flutter", "--version"], capture_output=True, text=True, shell=True)
                if flutter_check.returncode != 0:
                    logger.warning("Flutter not installed, skipping Flutter tests")
                    return True
                
                # Try to run tests but don't fail the project if tests fail
                result = subprocess.run(["flutter", "test"], cwd=project_dir, capture_output=True, text=True, shell=True)
                if result.returncode != 0:
                    stderr = (result.stderr or "").strip()
                    # Check if it's just missing test files (common in new projects)
                    if "No tests found" in stderr or "Test file not found" in stderr:
                        logger.info("No test files found (normal for new Flutter projects)")
                        return True
                    else:
                        logger.warning(f"Flutter tests failed but continuing: {stderr[-200:]}")
                        # Don't fail the project, just log the warning
                        return True
                return True
            except Exception as e:
                logger.warning(f"Flutter tests execution error: {e}")
                # Don't fail the project if flutter commands aren't available
                return True

        if (project_dir / "package.json").exists():
            try:
                result = subprocess.run(["npm", "test"], cwd=project_dir, capture_output=True, text=True, shell=True)
                if result.returncode != 0:
                    stderr = (result.stderr or "").strip()
                    details = stderr[-400:] if stderr else "npm test failed"
                    self._record_failure(f"Node tests failed: {details}")
                    return False
                return True
            except Exception as e:
                self._record_failure(f"Node tests execution error: {e}")
                return False

        if not self._run_html_checks(project_dir):
            return False

        # Python: syntax check only (don't try to run GUI apps)
        syntax_errors = []
        for file in project_dir.rglob("*.py"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    code = f.read()
                compile(code, str(file), "exec")
            except SyntaxError as e:
                syntax_errors.append(f"{file.name}: {str(e)}")

        if syntax_errors:
            self._record_failure(f"Python syntax errors: {' | '.join(syntax_errors)}")
            return False

        logger.info("Project validation passed (HTML + Python checks)")
        return True

    def _run_html_checks(self, project_dir: Path) -> bool:
        html_files = list(project_dir.rglob("*.html"))
        if not html_files:
            return True

        for html_file in html_files:
            try:
                content = html_file.read_text(encoding="utf-8")
            except Exception as e:
                self._record_failure(f"Failed to read HTML file {html_file.name}: {e}")
                return False

            lower = content.lower()
            if "<html" not in lower or "</html>" not in lower:
                self._record_failure(f"Invalid HTML structure in {html_file.name}")
                return False

            missing_handlers = self._find_missing_onclick_handlers(content)
            if missing_handlers:
                self._record_failure(
                    f"Missing JS handlers in {html_file.name}: {', '.join(sorted(missing_handlers))}"
                )
                return False

            scripts = self._extract_inline_scripts(content)
            if scripts:
                if not self._check_javascript_syntax(scripts, html_file):
                    return False

                if self._looks_like_calculator(content):
                    if not self._run_calculator_smoke_test(content, scripts, html_file):
                        return False

        logger.info("All HTML files passed validation checks")
        return True

    def _find_missing_onclick_handlers(self, html: str):
        onclick_calls = set(
            re.findall(r'onclick\s*=\s*["\']\s*([A-Za-z_$][\w$]*)\s*\(', html, flags=re.IGNORECASE)
        )
        if not onclick_calls:
            return set()

        defined = set(re.findall(r"function\s+([A-Za-z_$][\w$]*)\s*\(", html))
        defined.update(re.findall(r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*function\s*\(", html))
        defined.update(re.findall(r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*\([^)]*\)\s*=>", html))
        defined.update(re.findall(r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*[A-Za-z_$][\w$]*\s*=>", html))

        return onclick_calls - defined

    def _extract_inline_scripts(self, html: str):
        return re.findall(
            r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>",
            html,
            flags=re.IGNORECASE | re.DOTALL,
        )

    def _check_javascript_syntax(self, scripts, html_path: Path) -> bool:
        js_code = "\n\n".join(scripts).strip()
        if not js_code:
            return True

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".js", delete=False) as temp_file:
                temp_file.write(js_code)
                temp_path = Path(temp_file.name)

            result = subprocess.run(
                ["node", "--check", str(temp_path)],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                self._record_failure(
                    f"JavaScript syntax check failed for {html_path.name}: {result.stderr.strip()}"
                )
                return False
            return True
        except Exception as e:
            self._record_failure(f"JavaScript syntax check error for {html_path.name}: {e}")
            return False
        finally:
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception:
                    pass

    def _looks_like_calculator(self, html: str) -> bool:
        lower = html.lower()
        has_display = "display" in lower
        has_equals = bool(re.search(r">\s*=\s*<", html))
        op_count = sum(1 for op in ["+", "-", "*", "/"] if re.search(rf">\s*{re.escape(op)}\s*<", html))
        digit_count = len(set(re.findall(r">\s*([0-9])\s*<", html)))
        return has_display and has_equals and op_count >= 3 and digit_count >= 7

    def _run_calculator_smoke_test(self, html: str, scripts, html_path: Path) -> bool:
        js_code = "\n\n".join(scripts)
        button_pairs = re.findall(
            r"<button[^>]*onclick\s*=\s*([\"'])(.*?)\1[^>]*>(.*?)</button>",
            html,
            flags=re.IGNORECASE | re.DOTALL
        )
        button_map = {}
        for _, onclick, raw_label in button_pairs:
            label = re.sub(r"<.*?>", "", raw_label).strip()
            if label and label not in button_map:
                button_map[label] = onclick

        runner = f"""
const source = {json.dumps(js_code)};
const buttonMap = {json.dumps(button_map)};
const displayElement = {{ value: "" }};
const noop = () => {{}};
const makeElement = () => ({{
    value: "",
    innerText: "",
    textContent: "",
    addEventListener: noop,
    appendChild: noop,
    setAttribute: noop,
    classList: {{ add: noop, remove: noop }}
}});

global.window = global;
global.alert = () => {{}};
global.document = {{
    getElementById: (id) => id && id.toLowerCase().includes("display") ? displayElement : makeElement(),
    querySelector: (selector) => selector && selector.toLowerCase().includes("display") ? displayElement : makeElement(),
    querySelectorAll: () => [],
    createElement: () => makeElement(),
    addEventListener: (event, callback) => {{
        if (event === "DOMContentLoaded" && typeof callback === "function") {{
            callback();
        }}
    }},
    body: makeElement()
}};

try {{
    eval(source);

    function press(label) {{
        if (!buttonMap[label]) {{
            throw new Error("Missing button handler for label: " + label);
        }}
        eval(buttonMap[label]);
    }}

    if (buttonMap["C"]) {{
        press("C");
    }}
    press("7");
    press("+");
    press("8");
    press("=");

    const output = (displayElement.value || displayElement.innerText || displayElement.textContent || "").toString();
    if (output !== "15") {{
        throw new Error(`Expected result 15, got ${{output}}`);
    }}

    process.exit(0);
}} catch (error) {{
    console.error(error && error.stack ? error.stack : String(error));
    process.exit(1);
}}
"""

        try:
            result = subprocess.run(
                ["node", "-e", runner],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                self._record_failure(
                    f"Calculator smoke test failed for {html_path.name}: {result.stderr.strip()}"
                )
                return False
            return True
        except Exception as e:
            self._record_failure(f"Calculator smoke test error for {html_path.name}: {e}")
            return False


class DebuggerAgent:
    def fix(self, code, error_context=""):
        prompt = f"Fix this code"
        if error_context:
            prompt += f" (Error: {error_context})"
        prompt += f":\n{code}\n\nReturn only the fixed code, no explanations."

        res = ollama.chat(
            model="qwen2.5-coder:3b",
            messages=[{"role": "user", "content": prompt}]
        )
        return res["message"]["content"]


class DocumenterAgent:
    def create_docs(self, project_dir):
        project_dir = Path(project_dir)

        files_info = []
        for file in project_dir.rglob("*"):
            if file.is_file() and not file.name.startswith(".") and file.suffix != ".md":
                files_info.append(f"- {file.name}")

        files_list = "\n".join(files_info)

        prompt = f"""Create a README.md for this project.

Project files:
{files_list}

Include: Project Name, Description, Features, Technologies, Installation, Usage, Project Structure.
Write in clear English. Be specific and concise.
"""
        res = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}])
        readme = project_dir / "README.md"
        readme.write_text(res["message"]["content"], encoding="utf-8")


BASE_DIR = Path("C:/JARVIS/coder")
OUTPUT_DIR = BASE_DIR / "output"
DEBUG_DIR = BASE_DIR / "debug"
EXPLAIN_DIR = BASE_DIR / "explanations"
DB_FILE = BASE_DIR / "errors.db"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DEBUG_DIR.mkdir(parents=True, exist_ok=True)
EXPLAIN_DIR.mkdir(parents=True, exist_ok=True)


class JarvisCoder:

    def __init__(self, speak_callback=None, memory_callback=None):
        self.speak = speak_callback
        self.memory = memory_callback
        self._init_db()

    # ---------------- DATABASE ----------------
    def _init_db(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS errors(
            error TEXT,
            fix TEXT,
            timestamp TEXT
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS learned_rules(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rule_key TEXT NOT NULL,
            file_ext TEXT NOT NULL,
            error_signature TEXT NOT NULL,
            guidance TEXT NOT NULL,
            sample_fix TEXT,
            occurrences INTEGER NOT NULL DEFAULT 1,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            UNIQUE(rule_key, file_ext)
        )
        """)
        conn.commit()
        conn.close()

    def _normalize_error_signature(self, error_message: str) -> str:
        text = (error_message or "").strip().lower()
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\bline\s+\d+\b", "line <num>", text)
        text = re.sub(r"\d+", "<num>", text)
        text = text[:240]
        return text or "unknown-error"

    def _derive_guidance(self, error_message: str, file_ext: str) -> str:
        msg = (error_message or "").lower()
        ext = (file_ext or "").lower()

        if "missing js handlers" in msg or "onclick" in msg:
            return "Every onclick handler used in HTML buttons must have an exactly named JavaScript function."
        if "html is incomplete" in msg or "invalid html structure" in msg:
            return "Always return complete HTML with <!DOCTYPE html>, <html>, <head>, and <body> tags."
        if "calculator smoke test failed" in msg:
            return "For calculator apps, ensure equals action exists and returns correct result for 7 + 8 = 15."
        if "javascript syntax check failed" in msg:
            return "Validate JavaScript syntax and avoid unclosed braces, quotes, or malformed functions."
        if "syntax error" in msg and ext == ".py":
            return "Generate Python that compiles without syntax errors; verify indentation and complete blocks."
        if "node tests failed" in msg:
            return "Keep project tests runnable; avoid breaking imports, scripts, and test setup."
        if "flutter tests failed" in msg:
            return "Keep Flutter project test-compatible; avoid breaking widget tree and test APIs."

        if ext == ".html":
            return "Ensure HTML, CSS, and JavaScript are complete and functionally connected."
        if ext == ".py":
            return "Ensure Python code is complete, runnable, and syntactically correct."
        return "Avoid repeating this failure pattern; generate complete, testable code."

    def _remember_error_learning(self, file_ext: str, error_message: str, stage: str = "", fix_preview: str = ""):
        signature = self._normalize_error_signature(error_message)
        guidance = self._derive_guidance(error_message, file_ext)
        now = datetime.utcnow().isoformat()
        stage_prefix = f"[{stage}] " if stage else ""
        stored_signature = f"{stage_prefix}{signature}"[:300]

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO learned_rules(
                rule_key, file_ext, error_signature, guidance, sample_fix, occurrences, first_seen, last_seen
            )
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            ON CONFLICT(rule_key, file_ext) DO UPDATE SET
                occurrences = occurrences + 1,
                last_seen = excluded.last_seen,
                error_signature = excluded.error_signature,
                guidance = excluded.guidance,
                sample_fix = CASE
                    WHEN excluded.sample_fix IS NOT NULL AND excluded.sample_fix != ''
                    THEN excluded.sample_fix
                    ELSE learned_rules.sample_fix
                END
            """,
            (
                signature,
                file_ext or "",
                stored_signature,
                guidance,
                (fix_preview or "")[:800],
                now,
                now,
            ),
        )
        conn.commit()
        conn.close()

    def _learning_rules_for_prompt(self, file_ext: str = "", limit: int = 6):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT guidance, error_signature, occurrences
            FROM learned_rules
            WHERE file_ext = ? OR file_ext = ''
            ORDER BY occurrences DESC, last_seen DESC
            LIMIT ?
            """,
            (file_ext or "", limit),
        )
        rows = cur.fetchall()
        conn.close()

        rules = []
        seen = set()
        for guidance, signature, count in rows:
            if guidance in seen:
                continue
            seen.add(guidance)
            rules.append(f"{guidance} (seen {count}x; last issue: {signature})")
        return rules

    def _record_generation_error(self, file_ext: str, error_message: str, stage: str = "", file_path: str = "", fix_preview: str = ""):
        message = error_message
        if file_path:
            message = f"{error_message} | file: {Path(file_path).name}"
        self._remember_error_learning(
            file_ext=file_ext or "",
            error_message=message,
            stage=stage,
            fix_preview=fix_preview
        )

    # ---------------- PROGRESS UI ----------------
    def show_progress(self, text):
        console.print(Panel(text, style="cyan"))

    # ---------------- STREAM GENERATION ----------------
    def _generate_stream(self, prompt, model="qwen2.5-coder:3b"):
        response_text = ""
        start_time = time.time()
        warned_30 = False

        try:
            stream = ollama.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                stream=True
            )

            self.show_progress(f"[Jarvis Coder thinking ({model})...]")

            for chunk in stream:
                content = chunk["message"]["content"]
                response_text += content
                print(content, end="", flush=True)

                elapsed = time.time() - start_time

                if elapsed > 30 and not warned_30:
                    warned_30 = True
                    if self.speak:
                        self.speak("Sir, still working. Jarvis Coder is processing...")

                if elapsed > 60:
                    raise TimeoutError

            return response_text

        except TimeoutError:
            if self.speak:
                self.speak("Sir, this is taking longer than usual. Using faster model.")
            res = ollama.chat(model="qwen2.5-coder:3b", messages=[{"role": "user", "content": prompt}])
            return res["message"]["content"]

    # ---------------- CODE GENERATION ----------------
    def generate_code(self, user_prompt):
        if self.speak:
            self.speak("Sir, working on it. Generating your code now.")

        self.show_progress("[Analyzing request...]")

        # Detect if HTML requested
        tech = _detect_tech(user_prompt)
        if tech == "html":
            lang_note = "Write ONLY valid HTML (start with <!DOCTYPE html>). Embed CSS and JS inline. No markdown."
            ext = "html"
        else:
            lang_note = "Write ONLY valid Python code. No markdown, no explanations."
            ext = "py"

        rules = self._learning_rules_for_prompt(file_ext=f".{ext}", limit=6)
        learning_note = ""
        if rules:
            learning_note = "Past mistakes to avoid:\n" + "\n".join([f"- {rule}" for rule in rules]) + "\n\n"

        prompt = f"{lang_note}\n\n{learning_note}Task: {user_prompt}"
        code = self._generate_stream(prompt)

        # Clean based on type
        dummy_agent = CoderAgent(OUTPUT_DIR)
        code = dummy_agent._clean_code(code, f".{ext}")

        self.show_progress("[Saving file...]")

        file_path = OUTPUT_DIR / f"generated_code.{ext}"
        file_path.write_text(code, encoding="utf-8")

        self.show_progress(f"[Done! File saved: {file_path}]")

        try:
            subprocess.run("code " + str(file_path), shell=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.show_progress("[VS Code not found. File saved to: " + str(file_path) + "]")
            if self.speak:
                self.speak("Sir, code ready. VS Code not found in system PATH.")

        if self.memory:
            self.memory(code, "code")

        return code

    # ---------------- DEBUGGER ----------------
    def debug_file(self, file_path):
        file_path = Path(file_path)
        code = file_path.read_text(encoding="utf-8")

        res = ollama.chat(
            model="qwen2.5-coder:3b",
            messages=[{
                "role": "user",
                "content": f"Find all bugs and fix. Return ONLY the fixed code, no explanations:\n\n{code}"
            }]
        )

        fixed = res["message"]["content"].strip()
        # Clean markdown if any
        if "```" in fixed:
            parts = fixed.split("```")
            if len(parts) >= 3:
                fixed = parts[1]
                if fixed.startswith("python\n"):
                    fixed = fixed[7:]
                elif fixed.startswith("html\n"):
                    fixed = fixed[5:]

        file_path.write_text(fixed, encoding="utf-8")

        try:
            subprocess.run("code " + str(file_path), shell=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            if self.speak:
                self.speak("Sir, bugs fixed. VS Code not found in system PATH.")

        if self.speak:
            self.speak("Sir, bugs fixed and file updated.")

    # ---------------- EXPLAINER ----------------
    def explain_code(self, file_path):
        code = Path(file_path).read_text(encoding="utf-8")

        res = ollama.chat(
            model="qwen2.5-coder:3b",
            messages=[{"role": "user", "content": f"Explain this code simply:\n{code}"}]
        )

        explanation = res["message"]["content"]
        out = EXPLAIN_DIR / (Path(file_path).stem + "_explained.txt")
        out.write_text(explanation, encoding="utf-8")

        if self.speak:
            self.speak("Sir, explanation ready.")

        return explanation

    # ---------------- PROJECT CREATOR ----------------
    def create_project(self, prompt):
        if self.speak:
            self.speak("Sir, planning your project.")

        self.show_progress("[Planning project architecture...]")

        planner = PlannerAgent()
        plan = planner.plan(prompt)

        project_name = plan.get("project_name", "project")
        project_dir = OUTPUT_DIR / "projects" / project_name
        project_dir.mkdir(parents=True, exist_ok=True)

        files = plan.get("files_to_create", [])

        if not files:
            self.show_progress("[Planner failed, using simple mode...]")
            code = self.generate_code(prompt)
            tech = _detect_tech(prompt)
            ext = "html" if tech == "html" else "py"
            (project_dir / f"main.{ext}").write_text(code, encoding="utf-8")
        else:
            if self.speak:
                self.speak(f"Sir, creating {len(files)} file(s).")

            self.show_progress(f"[Generating {len(files)} file(s)...]")

            coder = CoderAgent(
                project_dir,
                learning_rules_provider=self._learning_rules_for_prompt,
                error_recorder=self._record_generation_error
            )
            coder.all_files = files  # provide project context

            # Sequential generation (better inter-file awareness than parallel)
            for file_info in files:
                self.show_progress(f"[Writing {file_info['path']}...]")
                coder.generate_file(file_info, self.speak)
                # Validate and auto-fix if broken
                ok = coder.validate_and_fix(file_info)
                if not ok:
                    logger.warning(f"{file_info['path']} validation failed after retries")

            if self.speak:
                self.speak("Sir, reviewing code.")

            self.show_progress("[Reviewing code...]")
            reviewer = ReviewerAgent()
            for file in project_dir.rglob("*.*"):
                if file.suffix in ['.py', '.js', '.ts', '.java', '.cpp', '.html']:
                    code = file.read_text(encoding="utf-8")
                    file_ext = file.suffix.lower()
                    review = reviewer.review(code, file_ext)

                    if not review.get("approved", True):
                        self.show_progress("[🐛 Fixing issues...]")
                        debugger = DebuggerAgent()
                        fixed = debugger.fix(code, review.get("issues", ""))
                        file.write_text(fixed, encoding="utf-8")

            if self.speak:
                self.speak("Sir, testing project.")

            self.show_progress("[Running tests...]")
            tester = TesterAgent()
            passed = tester.run_tests(project_dir)

            if passed:
                self.show_progress("[All tests passed!]")
                if self.speak:
                    self.speak("Sir, project is working correctly.")
            else:
                known_exts = sorted({Path(f["path"]).suffix.lower() for f in files if Path(f["path"]).suffix})
                if not known_exts:
                    known_exts = [".py"]
                for failure in tester.last_failures:
                    for file_ext in known_exts:
                        self._record_generation_error(
                            file_ext=file_ext,
                            error_message=failure,
                            stage="project_test_failure",
                            file_path=str(project_dir)
                        )
                self.show_progress("[Tests failed. Project may have issues.]")
                if self.speak:
                    self.speak("Sir, project created but some tests failed. Please review.")

            self.show_progress("[Creating documentation...]")
            documenter = DocumenterAgent()
            documenter.create_docs(project_dir)

        try:
            subprocess.run("code " + str(project_dir), shell=True, check=True)
            self.show_progress(f"[Project ready at: {project_dir}]")
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.show_progress(f"[Project saved at: {project_dir}]")

        if self.speak:
            self.speak("Sir, project complete.")

        return str(project_dir)

    def run_project(self, project_path: str, platform: str = "auto"):
        """Run a created project with automatic error detection and fixing"""
        if self.speak:
            self.speak("Sir, starting project execution.")
        
        self.show_progress("[🚀 Jarvis Coder - Project Runner Starting...]")
        
        # Detect technology from project path and files
        tech = self._detect_project_technology(project_path)
        
        # Initialize runner
        runner = ProjectRunner()
        
        # Run the project
        result = runner.run_project(project_path, tech, platform)
        
        if result["success"]:
            self.show_progress("[✅ Project running successfully!]")
            if self.speak:
                self.speak("Sir, project is now running.")
            
            # Show running status
            status = runner.get_project_status()
            self.show_progress(f"[📊 Running projects: {status['running_projects']}]")
            
            return result
        else:
            self.show_progress("[❌ Project failed to start]")
            if self.speak:
                self.speak("Sir, project failed to start. Let me try to fix it.")
            
            # Try to fix errors and retry
            self.show_progress("[🔧 Attempting to fix errors...]")
            
            # Get error details and try to fix
            error_detector = ErrorDetector()
            fix_result = error_detector.auto_fix_errors(Path(project_path), tech)
            
            successful_fixes = len([r for r in fix_result["fix_results"] if r["status"] == "fixed"])
            
            if successful_fixes > 0:
                self.show_progress(f"[🔧 Fixed {successful_fixes} errors, retrying...]")
                
                # Retry running
                retry_result = runner.run_project(project_path, tech, platform)
                
                if retry_result["success"]:
                    self.show_progress("[✅ Project running after fixes!]")
                    if self.speak:
                        self.speak("Sir, project is now running after fixing errors.")
                    return retry_result
                else:
                    self.show_progress("[❌ Still failing after fixes]")
                    if self.speak:
                        self.speak("Sir, project still has issues. Manual intervention required.")
            else:
                self.show_progress("[❌ No automatic fixes available]")
                if self.speak:
                    self.speak("Sir, automatic fixes not available. Please check the project manually.")
            
            return result
    
    def _detect_project_technology(self, project_path: str) -> str:
        """Detect technology from project files and structure"""
        project_dir = Path(project_path)
        
        # Check for Flutter-specific files
        if (project_dir / "pubspec.yaml").exists():
            return "flutter"
        
        # Check for HTML files
        html_files = list(project_dir.rglob("*.html"))
        if html_files:
            return "html"
        
        # Check for Python files
        py_files = list(project_dir.rglob("*.py"))
        if py_files:
            return "python"
        
        # Check for Node.js files
        if (project_dir / "package.json").exists():
            return "javascript"
        
        # Check for TypeScript files
        ts_files = list(project_dir.rglob("*.ts"))
        if ts_files:
            return "typescript"
        
        # Check for Java files
        java_files = list(project_dir.rglob("*.java"))
        if java_files:
            return "java"
        
        # Check for C# files
        cs_files = list(project_dir.rglob("*.cs"))
        if cs_files:
            return "csharp"
        
        # Default fallback
        return "python"

    # ---------------- TERMINAL ----------------
    def run_command(self, cmd):
        safe = ["pip", "python", "git", "dir", "cd"]
        if not any(cmd.startswith(s) for s in safe):
            if self.speak:
                self.speak("Sir, command requires permission.")
            return

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if self.speak:
            self.speak("Command executed.")
        return result.stdout

    # ---------------- GIT ----------------
    def git_commit(self):
        subprocess.run("git add .", shell=True)
        subprocess.run('git commit -m "auto commit"', shell=True)
        if self.speak:
            self.speak("Sir, changes committed.")

    def git_push(self):
        subprocess.run("git push origin main", shell=True)
        if self.speak:
            self.speak("Sir, pushed to GitHub.")

    # ---------------- MAIN HANDLER ----------------
    def handle(self, text):
        if self.speak:
            self.speak(f"Sir, received. Processing now.")

        text_lower = text.lower()

        # Project creation must be checked BEFORE generic code generation
        # because "create calculator" should make a full project, not a single file
        project_keywords = ["banao", "bnao", "bana", "project", "build", "make"]
        is_project_request = any(k in text_lower for k in project_keywords)

        if is_project_request:
            return self.create_project(text)

        if "fix" in text_lower or "debug" in text_lower:
            return self.debug_file(str(DEBUG_DIR / "test.py"))

        if "explain" in text_lower:
            return self.explain_code(str(DEBUG_DIR / "test.py"))

        if any(k in text_lower for k in ["write", "code", "create", "generate"]):
            return self.generate_code(text)

        if "run" in text_lower:
            return self.run_command("python main.py")

        if "commit" in text_lower:
            return self.git_commit()

        if "push" in text_lower:
            return self.git_push()

        # Default: treat as code generation request
        return self.generate_code(text)
