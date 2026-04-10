import logging
import asyncio
from dataclasses import dataclass, field
from typing import Callable, Any, Optional
from enum import Enum

logger = logging.getLogger("saga")


class SagaState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPENSATING = "compensating"
    FAILED = "failed"


@dataclass
class SagaStep:
    name: str
    action: Callable
    compensate: Optional[Callable] = None


@dataclass
class SagaContext:
    saga_id: str
    state: SagaState = SagaState.PENDING
    current_step: int = 0
    results: dict = field(default_factory=dict)
    error: str = ""


class SagaOrchestrator:
    """Orchestration-based SAGA pattern implementation.
    
    Executes steps sequentially. If any step fails, runs compensating
    transactions in reverse order for all completed steps.
    """

    def __init__(self, saga_id: str, steps: list[SagaStep]):
        self.saga_id = saga_id
        self.steps = steps
        self.context = SagaContext(saga_id=saga_id)

    async def execute(self, initial_data: dict) -> SagaContext:
        self.context.state = SagaState.RUNNING
        self.context.results["input"] = initial_data
        completed_steps: list[tuple[SagaStep, Any]] = []

        logger.info(f"SAGA [{self.saga_id}] Starting with {len(self.steps)} steps")

        for i, step in enumerate(self.steps):
            self.context.current_step = i
            logger.info(f"SAGA [{self.saga_id}] Step {i+1}/{len(self.steps)}: {step.name}")

            try:
                result = await step.action(self.context.results)
                self.context.results[step.name] = result
                completed_steps.append((step, result))
                logger.info(f"SAGA [{self.saga_id}] Step '{step.name}' completed")

            except Exception as e:
                logger.error(f"SAGA [{self.saga_id}] Step '{step.name}' failed: {e}")
                self.context.error = str(e)
                self.context.state = SagaState.COMPENSATING

                # Run compensating transactions in reverse
                await self._compensate(completed_steps)
                self.context.state = SagaState.FAILED
                return self.context

        self.context.state = SagaState.COMPLETED
        logger.info(f"SAGA [{self.saga_id}] Completed successfully")
        return self.context

    async def _compensate(self, completed_steps: list[tuple[SagaStep, Any]]):
        logger.info(f"SAGA [{self.saga_id}] Compensating {len(completed_steps)} steps")

        for step, result in reversed(completed_steps):
            if step.compensate is None:
                logger.info(f"SAGA [{self.saga_id}] No compensation for '{step.name}' (read-only)")
                continue
            try:
                await step.compensate(self.context.results)
                logger.info(f"SAGA [{self.saga_id}] Compensated '{step.name}'")
            except Exception as e:
                logger.error(
                    f"SAGA [{self.saga_id}] Compensation failed for '{step.name}': {e}. "
                    "Manual intervention may be required."
                )
