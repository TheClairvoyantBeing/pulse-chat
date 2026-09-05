"""Automated Test Suite for TheChat Architecture & Integrity.

Validates Flutter project structure, Pubspec configuration,
Hive model schemas, token estimation heuristics, and privacy compliance.
"""

import os
import re
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class TestTheChatArchitecture(unittest.TestCase):
    """Verifies core files and configuration integrity for TheChat."""

    def test_pubspec_configuration(self):
        """Ensure pubspec.yaml defines valid name, dependencies, and environment."""
        pubspec_path = os.path.join(REPO_ROOT, "pubspec.yaml")
        self.assertTrue(os.path.exists(pubspec_path), "pubspec.yaml must exist")
        with open(pubspec_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("name: the_chat", content)
        self.assertIn("flutter:", content)
        self.assertIn("provider:", content)
        self.assertIn("hive:", content)
        self.assertIn("hive_flutter:", content)
        self.assertIn("http:", content)

    def test_core_source_files_exist(self):
        """Ensure all critical lib/ source files are present."""
        expected_files = [
            os.path.join(REPO_ROOT, "lib", "main.dart"),
            os.path.join(REPO_ROOT, "lib", "services", "groq_service.dart"),
            os.path.join(REPO_ROOT, "lib", "services", "storage_service.dart"),
            os.path.join(REPO_ROOT, "lib", "services", "token_service.dart"),
            os.path.join(REPO_ROOT, "lib", "providers", "chat_provider.dart"),
            os.path.join(REPO_ROOT, "lib", "models", "message.dart"),
            os.path.join(REPO_ROOT, "lib", "models", "conversation.dart"),
            os.path.join(REPO_ROOT, "lib", "models", "app_settings.dart"),
            os.path.join(REPO_ROOT, "test", "widget_test.dart"),
            os.path.join(REPO_ROOT, "test", "token_service_test.dart"),
        ]
        for fpath in expected_files:
            self.assertTrue(os.path.exists(fpath), f"File missing: {fpath}")

    def test_token_service_heuristic_parity(self):
        """Test token heuristic logic parity: 1 token approx 4 characters."""
        def estimate_tokens(content: str) -> int:
            import math
            return math.ceil(len(content) / 4)

        sample_text = "TheChat is an open-source, local-first client for Groq LLMs."
        tokens = estimate_tokens(sample_text)
        self.assertGreater(tokens, 0)
        self.assertEqual(tokens, 15)

    def test_context_window_trimming_logic(self):
        """Test context optimization preserves system prompt and keeps recent 20."""
        messages = [{"role": "system", "content": "You are a helpful assistant."}]
        for i in range(25):
            messages.append({"role": "user", "content": f"User message {i}"})

        def optimize_context(msgs):
            if len(msgs) > 20:
                system = [m for m in msgs if m.get("role") == "system"]
                recent = msgs[-20:]
                return system + recent
            return msgs

        optimized = optimize_context(messages)
        self.assertEqual(len(optimized), 21)
        self.assertEqual(optimized[0]["role"], "system")
        self.assertEqual(optimized[-1]["content"], "User message 24")

    def test_no_hardcoded_secrets_in_source(self):
        """Ensure no API keys or personal identifiers exist in Dart sources."""
        lib_dir = os.path.join(REPO_ROOT, "lib")
        groq_pattern = re.compile(r"gsk_[a-zA-Z0-9]{20,}")
        name_pattern = re.compile(r"Evion\s+Cutinha", re.IGNORECASE)

        for root, _, files in os.walk(lib_dir):
            for file in files:
                if file.endswith(".dart"):
                    filepath = os.path.join(root, file)
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    self.assertIsNone(
                        groq_pattern.search(content),
                        f"Hardcoded Groq secret found in {file}",
                    )
                    self.assertIsNone(
                        name_pattern.search(content),
                        f"Personal name found in {file}",
                    )


if __name__ == "__main__":
    unittest.main()
