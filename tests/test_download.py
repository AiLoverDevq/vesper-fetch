import importlib.util
import pathlib
import unittest
from unittest.mock import patch

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "download.py"
spec = importlib.util.spec_from_file_location("vesper_download", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class DownloadSafetyTests(unittest.TestCase):
    def test_rejects_http(self):
        with self.assertRaises(ValueError):
            mod.validate_url("http://example.com/file.zip")

    def test_rejects_credentials(self):
        with self.assertRaises(ValueError):
            mod.validate_url("https://user:pass@example.com/file.zip")

    def test_rejects_nonstandard_port(self):
        with self.assertRaises(ValueError):
            mod.validate_url("https://example.com:8443/file.zip")

    def test_rejects_control_characters(self):
        with self.assertRaises(ValueError):
            mod.validate_url("https://example.com/file\nInjected: yes")

    def test_rejects_private_dns(self):
        records = [(None, None, None, None, ("127.0.0.1", 443))]
        with patch.object(mod.socket, "getaddrinfo", return_value=records):
            with self.assertRaises(ValueError):
                mod.resolve_public("example.com", 443)

    def test_accepts_public_dns(self):
        records = [(None, None, None, None, ("93.184.216.34", 443))]
        with patch.object(mod.socket, "getaddrinfo", return_value=records):
            self.assertEqual(mod.resolve_public("example.com", 443), ["93.184.216.34"])

if __name__ == "__main__":
    unittest.main()
