"""The site's clock. Normal mode = real time. Demo mode = a fake 'now' that still ticks in real time."""
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

def _real_now():
    """Current India time (naive), so a server in any timezone shows the right status."""
    return datetime.now(IST).replace(tzinfo=None)

_anchor = None
_started = None

def enable_demo(start):
    global _anchor, _started
    _anchor, _started = start, _real_now()

def is_demo():
    return _anchor is not None

def now():
    if _anchor is None:
        return _real_now()
    return _anchor + (_real_now() - _started)
