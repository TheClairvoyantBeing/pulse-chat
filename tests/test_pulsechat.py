"""Automated Test Suite for PulseChat-Studio."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Add server directory to sys.path
SERVER_DIR = Path(__file__).resolve().parent.parent / "server"
sys.path.insert(0, str(SERVER_DIR))

from db import database
from core import context_manager, llm_router

class TestPulseChatCore(unittest.TestCase):
    def setUp(self):
        self._tmp_dir = Path(tempfile.mkdtemp())
        self._orig_db_path = database.DB_PATH
        database.DB_PATH = self._tmp_dir / "pulsechat_test.db"
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self._orig_db_path
        shutil.rmtree(self._tmp_dir, ignore_errors=True)

    def test_database_crud(self):
        """Test conversation creation, message addition, and retrieval."""
        conv = database.create_conversation("Test Conversation", "llama-3.3-70b-versatile")
        conv_id = conv["id"]
        self.assertIsNotNone(conv_id)
        self.assertEqual(conv["title"], "Test Conversation")

        # Add user message
        msg1 = database.add_message(conv_id, "user", "Hello world", tokens=2)
        self.assertEqual(msg1["role"], "user")

        # Add assistant message
        msg2 = database.add_message(conv_id, "assistant", "Hello! How can I help?", tokens=6)
        self.assertEqual(msg2["role"], "assistant")

        # Retrieve conversation
        retrieved = database.get_conversation(conv_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(len(retrieved["messages"]), 2)

        # Delete conversation
        success = database.delete_conversation(conv_id)
        self.assertTrue(success)
        self.assertIsNone(database.get_conversation(conv_id))

    def test_context_window_optimization(self):
        """Test token budgeting and sliding window truncation."""
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Turn 1: History question."},
            {"role": "assistant", "content": "Turn 1 answer with some details."},
            {"role": "user", "content": "Turn 2: Modern technology question."},
            {"role": "assistant", "content": "Turn 2 answer."},
            {"role": "user", "content": "Latest query: Give me a Python summary."}
        ]

        # Test with ample budget
        ample = context_manager.optimize_context(messages, max_tokens=1000)
        self.assertEqual(len(ample), len(messages))

        # Test with constrained budget (forces truncation)
        tight = context_manager.optimize_context(messages, max_tokens=30)
        # Should keep system message, latest user turn, and insert context note
        self.assertTrue(any(m["role"] == "system" for m in tight))
        self.assertTrue(tight[-1]["content"] == "Latest query: Give me a Python summary.")

    def test_llm_stream_generator(self):
        """Test mock streaming generator yields tokens."""
        messages = [{"role": "user", "content": "Write a python binary search."}]
        tokens = list(llm_router.stream_llm(messages, model="neural-mock"))
        full_text = "".join(tokens)
        self.assertTrue(len(tokens) > 5)
        self.assertIn("binary_search", full_text)

if __name__ == "__main__":
    unittest.main()
