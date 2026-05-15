import json
import ollama

class PlannerAgent:

    def plan(self, request):

        prompt = f"""
Create full project architecture:
{request}

Return JSON with tech_stack, files_to_create
"""

        res = ollama.chat(
            model="codellama",
            messages=[{"role": "user", "content": prompt}]
        )

        try:
            return json.loads(res["message"]["content"])
        except:
            return {}
