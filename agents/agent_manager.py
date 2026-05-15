from pathlib import Path
import json
import sqlite3
from loguru import logger
import ollama

DB = Path("C:/JARVIS/agents/tasks.db")

class ManagerAgent:

    def create_plan(self, request):

        prompt = f"""
You are a software project manager AI.

Owner request: {request}

Return JSON:
{{
"project_name": "",
"total_tasks": 0,
"estimated_time": "",
"task_queue": []
}}
"""

        res = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": prompt}]
        )

        try:
            return json.loads(res["message"]["content"])
        except:
            logger.error("Manager failed JSON")
            return {}
