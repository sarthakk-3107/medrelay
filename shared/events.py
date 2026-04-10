import json
import asyncio
import logging
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, List, Any
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class Event:
    event_type: str
    payload: Dict[str, Any]
    event_id: str = ""
    timestamp: str = ""
    source: str = ""

    def __post_init__(self):
        if not self.event_id:
            import uuid
            self.event_id = uuid.uuid4().hex
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, data: str) -> "Event":
        return cls(**json.loads(data))


class EventBus:
    """In-memory event bus (replaces SQS/SNS for local development).
    In production, swap this with SQS/SNS client."""

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._queue: asyncio.Queue = asyncio.Queue()
        self._running = False

    def subscribe(self, event_type: str, handler: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)
        logger.info(f"Subscribed to {event_type}")

    async def publish(self, event: Event):
        await self._queue.put(event)
        logger.info(f"Published event: {event.event_type} [{event.event_id}]")

    async def start(self):
        self._running = True
        logger.info("EventBus started")
        while self._running:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                handlers = self._subscribers.get(event.event_type, [])
                for handler in handlers:
                    try:
                        await handler(event)
                    except Exception as e:
                        logger.error(f"Handler error for {event.event_type}: {e}")
            except asyncio.TimeoutError:
                continue

    async def stop(self):
        self._running = False


# Global event bus instance
event_bus = EventBus()
