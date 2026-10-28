"""Bounded receipt polling; only caller-classified transient exceptions retry."""
import asyncio
import time


def query_transient(status, message, details):
    """Only read-only receipt queries; never command re-send or generic cancellation."""
    if status in (4, 14):
        return 'deadline-exceeded' if status == 4 else 'unavailable'
    if status == 1 and message == 'Timeout expired' and details == b'':
        return 'cancelled-transport-timeout'
    return None


async def receipt(query, identity, transient, seconds=35, observations=None):
    end = time.monotonic()+seconds
    attempts = 0
    while True:
        remaining = end-time.monotonic()
        if remaining<=0:
            raise TimeoutError('receipt deadline')
        try:
            values = await query(min(2,remaining))
            if identity in values:
                return values[identity]
        except Exception as exc:
            classification = transient(exc)
            if not classification:
                raise
            attempts += 1
            if observations is not None:
                observations.append({'classification':classification,'attempt':attempts})
            if attempts>35:
                raise TimeoutError('receipt transient cap') from exc
        await asyncio.sleep(min(.1,max(0,end-time.monotonic())))
