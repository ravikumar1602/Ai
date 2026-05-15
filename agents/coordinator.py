from pathlib import Path
import threading
import time

from loguru import logger

from agents.agent_manager import ManagerAgent
from agents.planner_agent import PlannerAgent
from agents.coder_agent import CoderAgent
from agents.reviewer_agent import ReviewerAgent
from agents.tester_agent import TesterAgent
from agents.debugger_agent import DebuggerAgent
from agents.documenter_agent import DocumenterAgent


BASE = Path("C:/JARVIS/coder/projects")

class Coordinator:

    def __init__(self, speak=None):

        self.speak = speak

        self.manager = ManagerAgent()
        self.planner = PlannerAgent()
        self.reviewer = ReviewerAgent()
        self.tester = TesterAgent()
        self.debugger = DebuggerAgent()
        self.documenter = DocumenterAgent()

    # ---------------- MAIN ----------------

    def build_project(self, request):

        if self.speak:
            self.speak("Sir, planning your project.")

        plan = self.planner.plan(request)

        project_name = plan.get("project_name", "project")
        project_dir = BASE / project_name
        project_dir.mkdir(parents=True, exist_ok=True)

        files = plan.get("files_to_create", [])

        if self.speak:
            self.speak("Sir, starting parallel coding.")

        coder = CoderAgent(project_dir)

        threads = []

        for file in files[:3]:  # limit 3 parallel
            t = threading.Thread(target=coder.generate_file, args=(file,))
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

        if self.speak:
            self.speak("Sir, reviewing code.")

        # simple review
        for file in project_dir.rglob("*.*"):

            code = file.read_text()
            review = self.reviewer.review(code)

            if not review.get("approved", True):

                fixed = self.debugger.fix(code)
                file.write_text(fixed)

        if self.speak:
            self.speak("Sir, testing project.")

        self.tester.run_tests(project_dir)

        self.documenter.create_docs(project_dir)

        if self.speak:
            self.speak("Sir, project complete.")

    # ---------------- STATUS ----------------

    def status(self):
        return "Agents active and working"
