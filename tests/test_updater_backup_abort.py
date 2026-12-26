"""Regression for a backup worker that remains blocked even after kill."""
import subprocess
import unittest
from unittest.mock import Mock, patch

from core import updater


class BackupAbortTests(unittest.TestCase):
    def test_ctrl_c_and_timeout_do_not_wait_forever_for_worker(self):
        for first, reason in ((KeyboardInterrupt(), 'cancelled'),
                              (subprocess.TimeoutExpired('backup', 1), 'backup_timeout')):
            with self.subTest(reason=reason):
                worker = Mock(pid=123)
                worker.wait.side_effect = [first, subprocess.TimeoutExpired('backup', 0.5)]
                worker.poll.return_value = None
                with patch.object(updater.subprocess, 'Popen', return_value=worker):
                    with self.assertRaises(updater.BackupAborted) as caught:
                        updater.backup_database('/not-opened.db', timeout=1)
                self.assertEqual(caught.exception.reason, reason)
                self.assertTrue(caught.exception.worker_pending)
                first_wait, cleanup_wait = [call.kwargs['timeout'] for call in worker.wait.call_args_list]
                self.assertGreater(first_wait, 0)
                self.assertLessEqual(first_wait, 1)
                self.assertEqual(cleanup_wait, 0.5)
                worker.kill.assert_called_once()

    def test_cancelled_cli_reports_pending_worker_and_returns_130(self):
        error = updater.BackupAborted('cancelled', 123, True, '/receipt.json')
        with patch.object(updater, 'detect_channel', return_value='dev'), \
             patch.object(updater, 'apply', side_effect=error):
            self.assertEqual(updater.main(['--db', '/not-opened.db']), 130)
