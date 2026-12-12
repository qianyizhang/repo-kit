import subprocess
import sys
import unittest


class CommandHelpTest(unittest.TestCase):
    def test_help_and_parse_errors_show_the_command_to_retry(self) -> None:
        for command in (
            "check docs",
            "check authoring",
            "check sizes",
            "bootstrap",
            "issues",
            "issues next",
            "plugin",
            "plugin status",
            "plugin verify",
            "plugin install",
            "plugin rollback",
            "status",
            "diff",
            "sync",
        ):
            for option in ("--help", "--bad-option"):
                with self.subTest(command=command, option=option):
                    result = subprocess.run(
                        [sys.executable, "-m", "repo_kit", *command.split(), option], capture_output=True, text=True
                    )
                    help_requested = option == "--help"
                    self.assertEqual(result.returncode, 0 if help_requested else 2)
                    output = result.stdout if help_requested else result.stderr
                    self.assertTrue(output.startswith(f"usage: repo-kit {command} "), output)
                    if not help_requested:
                        self.assertIn(f"repo-kit {command}: error:", output)
