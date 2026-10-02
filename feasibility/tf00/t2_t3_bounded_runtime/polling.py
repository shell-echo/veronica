"""Bounded receipt polling; only caller-classified transient exceptions retry."""
import asyncio
import time


async def receipt(query, identity, transient, seconds=35):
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
            if not transient(exc):
                raise
            attempts += 1
            if attempts>35:
                raise TimeoutError('receipt transient cap') from exc
        await asyncio.sleep(min(.1,max(0,end-time.monotonic())))
