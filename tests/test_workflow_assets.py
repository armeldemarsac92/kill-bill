from __future__ import annotations

from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


class WorkflowAssetsTests(unittest.TestCase):
    def test_publish_workflow_tests_and_archives_without_docker(self) -> None:
        workflow = (
            REPO_ROOT / ".github/workflows/publish-artifacts.yml"
        ).read_text(encoding="utf-8")

        self.assertIn("python -m unittest discover -s tests", workflow)
        self.assertIn("python -m compileall -q src tests", workflow)
        self.assertIn("python bin/otterstack-powerd --check-config", workflow)
        self.assertIn("tar -czf", workflow)
        self.assertNotIn("docker/", workflow.lower())
        self.assertNotIn("docker/build-push-action", workflow.lower())
        self.assertNotIn("ghcr.io", workflow.lower())


if __name__ == "__main__":
    unittest.main()
