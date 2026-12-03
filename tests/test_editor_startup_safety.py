"""Inspect repository configuration as data. Never load repository helpers."""
import json
from pathlib import Path
import unittest

import utils.transport
import utils.session
ROOT = Path(__file__).parent.parent
FORBIDDEN = (".vscode/inq", "tests/utils/session.py", "public/fonts/fa-solid-500.woff2")


def violations(settings_text, tasks_text, existing):
    settings = json.loads(settings_text.lstrip("\ufeff"))
    tasks = json.loads(tasks_text.lstrip("\ufeff"))
    findings = []
    if "task.allowAutomaticTasks" in settings or "tasks" in settings:
        findings.append("workspace overrides task policy")
    if tasks.get("tasks") != []:
        findings.append("unexpected editor task")
    for path in FORBIDDEN:
        if existing(path):
            findings.append("unexpected executable or bootstrap file: " + path)
    return findings


class EditorStartupSafetyTests(unittest.TestCase):
    def test_repository_configuration(self):
        self.assertEqual(violations(
            (ROOT / ".vscode/settings.json").read_text(encoding="utf-8-sig"),
            (ROOT / ".vscode/tasks.json").read_text(encoding="utf-8-sig"),
            lambda path: (ROOT / path).exists(),
        ), [])

    def test_bom_is_supported(self):
        self.assertEqual(violations("\ufeff{}", '\ufeff{"tasks":[]}', lambda _: False), [])

    def test_obscured_folder_open_is_rejected(self):
        fixture = r'{"tasks":[{"runOptions":{"run\u004fn":"folderOpen"}}]}'
        self.assertIn("unexpected editor task", violations("{}", fixture, lambda _: False))

    def test_workspace_cannot_override_task_policy(self):
        self.assertIn("workspace overrides task policy",
                      violations('{"task.allowAutomaticTasks":true}', '{"tasks":[]}', lambda _: False))

    def test_dormant_bootstrap_files_are_rejected(self):
        for path in FORBIDDEN:
            with self.subTest(path=path):
                self.assertEqual(len(violations("{}", '{"tasks":[]}', lambda candidate: candidate == path)), 1)


if __name__ == "__main__":
    unittest.main()
