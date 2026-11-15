"""Keep cooperative background reads from monopolizing the HTTP owner.

No threads, subprocesses, retries or GUI actions. An interrupted read retains
its last committed cursor; the existing observer records an error/backoff.
"""
from contextlib import contextmanager
import signal
import threading


class BackgroundBudgetExceeded(Exception):
    pass


@contextmanager
def budget(seconds=5):
    # The production server is on the main thread. Test embedding must opt in
    # explicitly rather than installing process-wide signals from a thread.
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    prior_timer=signal.getitimer(signal.ITIMER_REAL)
    if prior_timer!=(0.0,0.0):
        raise BackgroundBudgetExceeded('Another timer owns this process; background measurement deferred.')
    def exhausted(signum,frame):
        raise BackgroundBudgetExceeded('Background measurement yielded after 5 seconds; saved values and cursors retained.')
    prior=signal.signal(signal.SIGALRM,exhausted)
    signal.setitimer(signal.ITIMER_REAL,seconds)
    try:yield
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,prior)
