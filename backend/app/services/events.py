"""In-process fan-out of live updates to open WebSockets (one backend process)."""

import asyncio

_listeners: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]] = set()


def subscribe() -> tuple[asyncio.AbstractEventLoop, asyncio.Queue]:
    listener = (asyncio.get_running_loop(), asyncio.Queue())
    _listeners.add(listener)
    return listener


def unsubscribe(listener) -> None:
    _listeners.discard(listener)


def publish(event: dict) -> None:
    """Safe to call from any thread."""
    for loop, queue in list(_listeners):
        if not loop.is_closed():
            loop.call_soon_threadsafe(queue.put_nowait, event)
