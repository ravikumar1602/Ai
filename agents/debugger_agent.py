import ollama

class DebuggerAgent:

    def fix(self, code):

        res = ollama.chat(
            model="codellama",
            messages=[{
                "role": "user",
                "content": f"Fix this code:\n{code}"
            }]
        )

        return res["message"]["content"]
