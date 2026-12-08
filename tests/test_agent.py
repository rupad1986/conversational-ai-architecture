import unittest

from agent.guardrails import check_input, check_output
from agent.intents import detect_intent
from agent.orchestrator import Agent


class TestIntents(unittest.TestCase):
    def test_status_with_id(self):
        intent = detect_intent("status of authorization AUTH-1001")
        self.assertEqual(intent.name, "check_authorization_status")
        self.assertEqual(intent.entities["auth_id"], "AUTH-1001")

    def test_fallback(self):
        self.assertEqual(detect_intent("zebra quantum banana").name, "fallback")


class TestGuardrails(unittest.TestCase):
    def test_pii_redacted(self):
        result = check_input("my ssn is 123-45-6789")
        self.assertTrue(result.allowed)
        self.assertIn("[SSN_REDACTED]", result.redacted_text)

    def test_out_of_scope_blocked(self):
        self.assertFalse(check_input("please diagnose me").allowed)

    def test_unsafe_promise_blocked(self):
        self.assertFalse(check_output("this is guaranteed approved").allowed)


class TestAgent(unittest.TestCase):
    def setUp(self):
        self.agent = Agent()

    def test_multi_turn_slot_filling(self):
        r1 = self.agent.handle("s1", "check my auth status")
        self.assertIn("authorization ID", r1.text)
        r2 = self.agent.handle("s1", "AUTH-1001")
        self.assertIn("approved", r2.text)
        self.assertEqual(r2.tool_used, "get_authorization_status")

    def test_handoff_on_human_request(self):
        r = self.agent.handle("s2", "talk to a real person")
        self.assertTrue(r.handoff)

    def test_submit_flow(self):
        r = self.agent.handle("s3", "submit a request for physical therapy")
        self.assertIn("Submitted", r.text)
        self.assertIn("AUTH-", r.text)


if __name__ == "__main__":
    unittest.main()
