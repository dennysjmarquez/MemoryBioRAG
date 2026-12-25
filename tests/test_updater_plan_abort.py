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
                first_wait, cleanup_wait = [call.kwargs['timeout'] for call in worker.wait.call_args_list]
                self.assertGreater(first_wait, 0)
                self.assertLessEqual(first_wait, 1)
                self.assertEqual(cleanup_wait, 0.5)

    def test_wait_reports_elapsed_time_without_claiming_progress(self):
        worker = Mock()
        worker.wait.side_effect = [subprocess.TimeoutExpired('plan', 10), 0]
        stderr = io.StringIO()
        with patch.object(updater.time, 'monotonic', side_effect=[0, 0, 10, 10]), \
             contextlib.redirect_stderr(stderr):
            self.assertEqual(updater._wait_with_progress(worker, timeout=30,
                                                         stage='update checks'), 0)
        self.assertIn('still waiting for update checks (10s elapsed', stderr.getvalue())

    def test_cli_reports_cancelled_plan_without_applying(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), \
             patch.object(updater, 'detect_channel', return_value='dev'), \
             patch.object(updater, 'supervised_plan', side_effect=updater.PlanAborted(
                 cancelled=True, worker_pending=True)), patch.object(updater, 'apply') as apply:
            self.assertEqual(updater.main(['--dry-run', '--db', '/unused.db']), 130)
        self.assertIn('No update was applied', stderr.getvalue())
        apply.assert_not_called()

    def test_git_failure_reports_stage_without_dumping_command(self):
        from core import update_plan_worker
        stdout, stderr = io.StringIO(), io.StringIO()

        def fail(*args, phase, **kwargs):
            phase('remote')
            raise subprocess.CalledProcessError(1, ['git', 'fetch', 'sensitive-url'])

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), \
             patch.object(update_plan_worker.sys, 'argv', ['worker', '/unused', 'dev', '/unused.db']), \
             patch.object(update_plan_worker, 'plan', side_effect=fail):
            self.assertEqual(update_plan_worker.main(), 1)
        self.assertIn('checking the update source', stderr.getvalue())
        self.assertIn('"cause": "git_failed"', stdout.getvalue())
        self.assertNotIn('sensitive-url', stdout.getvalue())

    def test_cli_reports_storage_check_failure(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), \
             patch.object(updater, 'detect_channel', return_value='dev'), \
             patch.object(updater, 'supervised_plan', side_effect=updater.PlanCheckFailed('database', 'io_error')):
            self.assertEqual(updater.main(['--dry-run', '--db', '/unused.db']), 1)
        self.assertIn('checking the memory database', stderr.getvalue())
        self.assertIn('No update was applied', stderr.getvalue())
