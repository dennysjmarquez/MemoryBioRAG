"""Early planning failures cannot reach the update apply phases."""
import contextlib
import io
import subprocess
import unittest
from unittest.mock import Mock, patch

from core import updater


class PlanAbortTests(unittest.TestCase):
    def test_worker_wait_is_bounded_after_cancel_and_timeout(self):
        for first in (KeyboardInterrupt(), subprocess.TimeoutExpired('plan', 1)):
            with self.subTest(first=type(first).__name__):
                worker = Mock(pid=123)
                worker.wait.side_effect = [first, subprocess.TimeoutExpired('plan', 0.5)]
                worker.poll.return_value = None
                with patch.object(updater.subprocess, 'Popen', return_value=worker), \
                     patch.object(updater.os, 'killpg', create=True):
                    with self.assertRaises(updater.PlanAborted) as caught:
                        updater.supervised_plan('/unused', 'dev', timeout=1)
                self.assertEqual(caught.exception.cancelled, isinstance(first, KeyboardInterrupt))
                self.assertTrue(caught.exception.worker_pending)
                self.assertEqual([call.kwargs['timeout'] for call in worker.wait.call_args_list], [1, 0.5])

    def test_cli_reports_cancelled_plan_without_applying(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), \
             patch.object(updater, 'detect_channel', return_value='dev'), \
             patch.object(updater, 'supervised_plan', side_effect=updater.PlanAborted(
                 cancelled=True, worker_pending=True)), patch.object(updater, 'apply') as apply:
            self.assertEqual(updater.main(['--dry-run', '--db', '/unused.db']), 130)
        self.assertIn('No update was applied', stderr.getvalue())
        apply.assert_not_called()
