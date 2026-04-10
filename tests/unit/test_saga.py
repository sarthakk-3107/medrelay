import pytest
import asyncio
from saga.orchestrator import SagaOrchestrator, SagaStep, SagaState


@pytest.fixture
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


class TestSagaOrchestrator:

    @pytest.mark.asyncio
    async def test_successful_saga(self):
        """All steps succeed — SAGA completes."""
        call_log = []

        async def step1(ctx):
            call_log.append("step1")
            return {"val": 1}

        async def step2(ctx):
            call_log.append("step2")
            return {"val": 2}

        async def step3(ctx):
            call_log.append("step3")
            return {"val": 3}

        steps = [
            SagaStep("step1", step1),
            SagaStep("step2", step2),
            SagaStep("step3", step3),
        ]
        saga = SagaOrchestrator("test-1", steps)
        ctx = await saga.execute({"input_key": "input_val"})

        assert ctx.state == SagaState.COMPLETED
        assert call_log == ["step1", "step2", "step3"]
        assert ctx.results["step1"] == {"val": 1}
        assert ctx.results["step2"] == {"val": 2}
        assert ctx.results["step3"] == {"val": 3}

    @pytest.mark.asyncio
    async def test_compensation_on_failure(self):
        """Step 3 fails — compensations run in reverse for completed steps."""
        call_log = []

        async def step1(ctx):
            call_log.append("action1")
            return {"id": "a"}

        async def comp1(ctx):
            call_log.append("compensate1")

        async def step2(ctx):
            call_log.append("action2")
            return {"id": "b"}

        async def comp2(ctx):
            call_log.append("compensate2")

        async def step3(ctx):
            call_log.append("action3_fail")
            raise Exception("Step 3 exploded")

        async def comp3(ctx):
            call_log.append("compensate3")  # Should NOT be called

        steps = [
            SagaStep("step1", step1, comp1),
            SagaStep("step2", step2, comp2),
            SagaStep("step3", step3, comp3),
        ]
        saga = SagaOrchestrator("test-2", steps)
        ctx = await saga.execute({})

        assert ctx.state == SagaState.FAILED
        assert ctx.error == "Step 3 exploded"
        # Compensations should run in reverse: comp2 then comp1 (not comp3)
        assert call_log == ["action1", "action2", "action3_fail", "compensate2", "compensate1"]

    @pytest.mark.asyncio
    async def test_no_compensation_for_readonly_steps(self):
        """Steps without compensate=None are skipped during compensation."""
        call_log = []

        async def readonly_step(ctx):
            call_log.append("readonly")
            return {"exists": True}

        async def write_step(ctx):
            call_log.append("write")
            return {"id": "x"}

        async def comp_write(ctx):
            call_log.append("compensate_write")

        async def failing_step(ctx):
            raise Exception("Boom")

        steps = [
            SagaStep("readonly", readonly_step, compensate=None),
            SagaStep("write", write_step, compensate=comp_write),
            SagaStep("fail", failing_step),
        ]
        saga = SagaOrchestrator("test-3", steps)
        ctx = await saga.execute({})

        assert ctx.state == SagaState.FAILED
        # Only comp_write should run, readonly has no compensation
        assert call_log == ["readonly", "write", "compensate_write"]

    @pytest.mark.asyncio
    async def test_first_step_failure(self):
        """First step fails — no compensations to run."""
        async def bad_step(ctx):
            raise Exception("Immediate failure")

        steps = [SagaStep("bad", bad_step)]
        saga = SagaOrchestrator("test-4", steps)
        ctx = await saga.execute({})

        assert ctx.state == SagaState.FAILED
        assert ctx.error == "Immediate failure"

    @pytest.mark.asyncio
    async def test_context_passes_between_steps(self):
        """Each step can read results from previous steps."""
        async def step1(ctx):
            return {"patient_id": "p123"}

        async def step2(ctx):
            pid = ctx["step1"]["patient_id"]
            return {"appointment_for": pid}

        steps = [
            SagaStep("step1", step1),
            SagaStep("step2", step2),
        ]
        saga = SagaOrchestrator("test-5", steps)
        ctx = await saga.execute({})

        assert ctx.state == SagaState.COMPLETED
        assert ctx.results["step2"]["appointment_for"] == "p123"
