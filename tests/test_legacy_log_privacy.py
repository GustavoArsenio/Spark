"""Privacy regression gate for the tracked legacy Spark REPL logs."""

import ipaddress
import re
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LEGACY_LOGS = (
    "clustering_exemple",
    "KMeansCluster",
    "hack_test",
    "tree_test",
)
RFC1918_NETWORKS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
SHELL_PROMPT_LOGS = {"clustering_exemple", "hack_test"}


class LegacyLogPrivacyTest(unittest.TestCase):
    def _read_logs(self):
        for name in LEGACY_LOGS:
            path = REPOSITORY_ROOT / name
            self.assertTrue(path.is_file(), msg=f"required legacy log is missing: {name}")
            yield name, path.read_text(encoding="utf-8")

    def test_expected_logs_and_placeholders_exist(self):
        observed_names = []
        required_placeholders = (
            "<PRIVATE_IP>",
            "<INTERFACE>",
            "/home/USER",
        )
        for name, text in self._read_logs():
            observed_names.append(name)
            self.assertTrue(
                all(token in text for token in required_placeholders),
                msg=f"{name}: required privacy placeholders are missing",
            )
            if name in SHELL_PROMPT_LOGS:
                self.assertIn(
                    "USER@<HOSTNAME>",
                    text,
                    msg=f"{name}: shell prompt placeholder is missing",
                )
        self.assertEqual(observed_names, list(LEGACY_LOGS))

    def test_no_rfc1918_addresses(self):
        ipv4_pattern = re.compile(
            r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"
        )
        for name, text in self._read_logs():
            has_private_address = False
            for candidate in ipv4_pattern.findall(text):
                try:
                    address = ipaddress.ip_address(candidate)
                except ValueError:
                    continue
                if any(address in network for network in RFC1918_NETWORKS):
                    has_private_address = True
                    break
            self.assertFalse(
                has_private_address,
                msg=f"{name}: RFC1918 address must be replaced by <PRIVATE_IP>",
            )

    def test_home_paths_use_placeholder(self):
        for name, text in self._read_logs():
            home_users = re.findall(r"/home/([^/\s]+)", text)
            self.assertTrue(
                all(user == "USER" for user in home_users),
                msg=f"{name}: home path must use /home/USER",
            )

    def test_spark_runtime_metadata_uses_placeholders(self):
        pattern = re.compile(
            r"Your hostname,\s+(?P<host>\S+).*?"
            r"\(on interface (?P<interface>[^)]+)\)"
        )
        for name, text in self._read_logs():
            for match in pattern.finditer(text):
                placeholders_are_valid = (
                    match.group("host") == "<HOSTNAME>"
                    and match.group("interface") == "<INTERFACE>"
                )
                self.assertTrue(
                    placeholders_are_valid,
                    msg=f"{name}: Spark metadata must use hostname/interface placeholders",
                )

    def test_shell_prompts_use_placeholders(self):
        prompt_pattern = re.compile(
            r"^(?P<user>[^@\s]+)@(?P<host>[^:\s]+):",
            flags=re.MULTILINE,
        )
        for name, text in self._read_logs():
            for match in prompt_pattern.finditer(text):
                placeholders_are_valid = (
                    match.group("user") == "USER"
                    and match.group("host") == "<HOSTNAME>"
                )
                self.assertTrue(
                    placeholders_are_valid,
                    msg=f"{name}: shell prompt must use USER@<HOSTNAME>",
                )


if __name__ == "__main__":
    unittest.main()
