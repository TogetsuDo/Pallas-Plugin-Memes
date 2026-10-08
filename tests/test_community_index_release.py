import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).parents[1] / ".github/workflows/community-index-release.yml"


def workflow_script():
    lines = WORKFLOW.read_text().splitlines()
    start = next(index for index, line in enumerate(lines) if line.strip() == "run: |") + 1
    body = []
    for line in lines[start:]:
        if line and not line.startswith("          "):
            break
        body.append(line[10:] if line else "")
    return textwrap.dedent("\n".join(body))


class CommunityIndexReleaseTest(unittest.TestCase):
    def test_dispatch_arguments_and_rejections(self):
        with tempfile.TemporaryDirectory() as directory:
            gh = Path(directory) / "gh"
            capture = Path(directory) / "args"
            gh.write_text('#!/bin/bash\nprintf \'%s\\n\' "$@" > "$CAPTURE"\n')
            gh.chmod(0o755)
            env = os.environ | {
                "PATH": f"{directory}:{os.environ['PATH']}",
                "CAPTURE": str(capture),
                "GH_TOKEN": "synthetic",
            }
            script = workflow_script()

            env["GITHUB_REF_NAME"] = "v1.2.3"
            subprocess.run(["bash", "-c", script], env=env, check=True)
            assert capture.read_text().splitlines() == [
                "workflow",
                "run",
                "release-index-pr.yml",
                "--repo",
                "PallasBot/community-plugin-index",
                "--ref",
                "main",
                "-f",
                "plugin_id=memes",
                "-f",
                "version=1.2.3",
                "-f",
                "tag=v1.2.3",
            ]

            injected = Path(directory) / "injected"
            invalid_tags = ("v01.2.3", "v1.2", f"v1.2.3;touch {injected}")
            for invalid_tag in invalid_tags:
                env["GITHUB_REF_NAME"] = invalid_tag
                capture.unlink(missing_ok=True)
                assert subprocess.run(["bash", "-c", script], env=env, check=False).returncode != 0
                assert not capture.exists()
                assert not injected.exists()
            env["GITHUB_REF_NAME"] = "v1.2.3"
            env["GH_TOKEN"] = ""
            capture.unlink(missing_ok=True)
            assert subprocess.run(["bash", "-c", script], env=env, check=False).returncode != 0
            assert not capture.exists()


if __name__ == "__main__":
    unittest.main()
