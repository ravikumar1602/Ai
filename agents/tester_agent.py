import subprocess
from pathlib import Path
import re
import tempfile
import json

class TesterAgent:

    def run_tests(self, project_dir):
        project_dir = Path(project_dir)
        html_files = list(project_dir.rglob("*.html"))

        try:
            if not self._run_html_checks(project_dir):
                return False

            python_files = list(project_dir.rglob("*.py"))
            if python_files:
                for file in python_files:
                    compile(file.read_text(encoding="utf-8"), str(file), "exec")
                return True

            if html_files and not (project_dir / "package.json").exists():
                return True

            if (project_dir / "package.json").exists():
                result = subprocess.run(
                    ["npm", "test"],
                    cwd=project_dir,
                    capture_output=True,
                    text=True
                )
                return result.returncode == 0

            result = subprocess.run(
                ["pytest"],
                cwd=project_dir,
                capture_output=True,
                text=True
            )
            return result.returncode == 0

        except:
            return False

    def _run_html_checks(self, project_dir: Path) -> bool:
        html_files = list(project_dir.rglob("*.html"))
        if not html_files:
            return True

        for html_file in html_files:
            content = html_file.read_text(encoding="utf-8")
            lower = content.lower()
            if "<html" not in lower or "</html>" not in lower:
                return False

            missing_handlers = self._find_missing_onclick_handlers(content)
            if missing_handlers:
                return False

            scripts = self._extract_inline_scripts(content)
            if scripts:
                if not self._check_javascript_syntax(scripts):
                    return False
                if self._looks_like_calculator(content):
                    if not self._run_calculator_smoke_test(content, scripts):
                        return False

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

    def _check_javascript_syntax(self, scripts) -> bool:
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
            return result.returncode == 0
        except:
            return False
        finally:
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                except:
                    pass

    def _looks_like_calculator(self, html: str) -> bool:
        lower = html.lower()
        has_display = "display" in lower
        has_equals = bool(re.search(r">\s*=\s*<", html))
        op_count = sum(1 for op in ["+", "-", "*", "/"] if re.search(rf">\s*{re.escape(op)}\s*<", html))
        digit_count = len(set(re.findall(r">\s*([0-9])\s*<", html)))
        return has_display and has_equals and op_count >= 3 and digit_count >= 7

    def _run_calculator_smoke_test(self, html: str, scripts) -> bool:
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
    process.exit(1);
}}
"""
        try:
            result = subprocess.run(
                ["node", "-e", runner],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except:
            return False
