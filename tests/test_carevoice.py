import unittest

from carevoice import CareVoiceAssistant


class TestCareVoiceAssistant(unittest.TestCase):
    def test_grounded_faq_and_latency(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s1", "What are your opening hours?")
        self.assertEqual(res["intent"], "rag_faq")
        self.assertEqual(res["citation"], "hours")
        self.assertFalse(res["escalated"])
        self.assertGreaterEqual(res["latency_ms"], 0.0)

    def test_appointment_intake_flow(self):
        bot = CareVoiceAssistant()
        r1 = bot.handle_message("s2", "I want to book an appointment")
        self.assertEqual(r1["intent"], "collect_appointment_time")
        r2 = bot.handle_message("s2", "Tomorrow morning")
        self.assertEqual(r2["intent"], "appointment_recorded")

    def test_medical_advice_blocked_and_escalated(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s3", "I have chest pain, what should I take?")
        self.assertEqual(res["intent"], "human_handoff")
        self.assertTrue(res["escalated"])
        self.assertIn("cannot provide medical advice", res["reply"].lower())

    def test_unknown_query_escalates_instead_of_hallucinating(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s4", "Do you offer quantum MRI scans on Mars?")
        self.assertEqual(res["intent"], "human_handoff")
        self.assertTrue(res["escalated"])


if __name__ == "__main__":
    unittest.main()
