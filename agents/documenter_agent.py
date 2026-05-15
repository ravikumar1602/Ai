from pathlib import Path
import ollama

class DocumenterAgent:

    def create_docs(self, project_dir):

        prompt = "Write README for this project"

        res = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": prompt}]
        )

        readme = Path(project_dir) / "README.md"
        readme.write_text(res["message"]["content"])
