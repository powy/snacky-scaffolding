"""Throwaway: a slow test, to leave time to cancel the run by hand. Never merged."""

import time


def test_waits_long_enough_to_be_canceled() -> None:
    time.sleep(300)
