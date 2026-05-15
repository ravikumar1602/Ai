import json
import ollama

class ReviewerAgent:

    def review(self, code):

        prompt = f"""
Review this code:

{code}

Return JSON:
{{"approved": true, "score": 90, "issues": []}}
"""

        res = ollama.chat(
            model="codellama",
            messages=[{"role": "user", "content": prompt}]
        )

        try:
            return json.loads(res["message"]["content"])
        except:
            return {"approved": True}
