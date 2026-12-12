import unittest
from carevoice import CareVoiceAssistant


class TestCareVoiceAssistant(unittest.TestCase):
    def test_grounded_faq_and_latency(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s1", "What are your clinic opening hours?")
        self.assertEqual(res.intent, "clinic_faq")
        self.assertEqual(res.citation, "hours")
        self.assertGreaterEqual(res.latency_ms, 0.0)

    def test_appointment_intake_flow(self):
        bot = CareVoiceAssistant()
        r1 = bot.handle_message("s2", "I would like to see a doctor tomorrow.")
        self.assertEqual(r1.intent, "appointment_intake")
        r2 = bot.handle_message("s2", "Tomorrow morning")
        self.assertEqual(r2.intent, "appointment_recorded")
        self.assertIsNotNone(r2.recorded_request)

    def test_medical_advice_blocked_and_escalated(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s3", "Can you diagnose my chest pain?")
        self.assertTrue(res.escalated)
        self.assertEqual(res.intent, "medical_escalation")

    def test_unknown_query_escalates_instead_of_hallucinating(self):
        bot = CareVoiceAssistant()
        res = bot.handle_message("s4", "Do you offer quantum MRI scans on Mars?")
        self.assertTrue(res.escalated)
        self.assertEqual(res.intent, "fallback_unknown")


if __name__ == "__main__":
    unittest.main()
