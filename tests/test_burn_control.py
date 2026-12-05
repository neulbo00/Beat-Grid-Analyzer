"""Tests for safe FFmpeg pause/resume/stop state transitions."""

import unittest
from unittest.mock import patch

from beatgrid.burn_control import BurnControl


class FakeProcess:
    def __init__(self, pid):
        self.pid = pid
        self.calls = []

    def suspend(self):
        self.calls.append("suspend")

    def resume(self):
        self.calls.append("resume")

    def terminate(self):
        self.calls.append("terminate")


class BurnControlTests(unittest.TestCase):
    def test_pause_resume_controls_attached_process(self):
        child = FakeProcess(123)
        control = BurnControl()
        popen = type("Popen", (), {"pid": 123})()
        with patch("beatgrid.burn_control.psutil.Process", return_value=child):
            control.attach(popen)
        control.pause()
        self.assertTrue(control.paused)
        self.assertEqual(child.calls, ["suspend"])
        control.resume()
        self.assertFalse(control.paused)
        self.assertEqual(child.calls, ["suspend", "resume"])
        self.assertTrue(control.wait_until_resumed())

    def test_pause_state_is_applied_when_process_attaches_later(self):
        child = FakeProcess(456)
        control = BurnControl()
        control.pause()
        with patch("beatgrid.burn_control.psutil.Process", return_value=child):
            control.attach(type("Popen", (), {"pid": 456})())
        self.assertEqual(child.calls, ["suspend"])
        control.resume()
        self.assertEqual(child.calls, ["suspend", "resume"])

    def test_stop_resumes_and_terminates_active_process(self):
        child = FakeProcess(789)
        control = BurnControl()
        with patch("beatgrid.burn_control.psutil.Process", return_value=child):
            control.attach(type("Popen", (), {"pid": 789})())
        control.pause()
        control.request_stop()
        self.assertTrue(control.stop_requested)
        self.assertFalse(control.wait_until_resumed())
        self.assertEqual(child.calls, ["suspend", "resume", "terminate"])

    def test_detached_process_is_not_controlled_after_completion(self):
        child = FakeProcess(987)
        popen = type("Popen", (), {"pid": 987})()
        control = BurnControl()
        with patch("beatgrid.burn_control.psutil.Process", return_value=child):
            control.attach(popen)
        control.detach(popen)
        control.request_stop()
        self.assertEqual(child.calls, [])


if __name__ == "__main__":
    unittest.main()
