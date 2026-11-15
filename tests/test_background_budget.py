import signal,time,unittest
from unittest.mock import Mock,patch
from dreamer.background_budget import budget,BackgroundBudgetExceeded
from dreamer.capture_execution import Execution

class BackgroundBudgetTests(unittest.TestCase):
    def test_blocking_unit_yields_and_restores_handler(self):
        handler=signal.getsignal(signal.SIGALRM)
        with self.assertRaises(BackgroundBudgetExceeded):
            with budget(.02):time.sleep(1)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.0,0.0))
        self.assertEqual(signal.getsignal(signal.SIGALRM),handler)

    def test_exited_capture_is_reaped_without_group_signal(self):
        execution=object.__new__(Execution);child=Mock();child.poll.return_value=0;execution.child=child
        with patch('os.killpg',side_effect=PermissionError('must not signal')):execution._cleanup()
        child.wait.assert_called_once();self.assertIsNone(execution.child)
