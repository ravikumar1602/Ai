from pathlib import Path
import ollama

class CoderAgent:

    def __init__(self, project_dir):
        self.project_dir = Path(project_dir)

    def generate_file(self, file_info):

        path = self.project_dir / file_info["path"]
        path.parent.mkdir(parents=True, exist_ok=True)

        prompt = f"""
Create file: {file_info['path']}
Purpose: {file_info['purpose']}
Write full code only.
"""

        stream = ollama.chat(
            model="codellama",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )

        code = ""
        for chunk in stream:
            text = chunk["message"]["content"]
            print(text, end="", flush=True)
            code += text

        path.write_text(code)

        print(f"\nGenerated {path.name}")
