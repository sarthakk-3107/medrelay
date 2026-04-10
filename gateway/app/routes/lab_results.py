import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from gateway.app.grpc_clients.clients import clients
from proto import lab_result_pb2

router = APIRouter(prefix="/lab-results", tags=["lab-results"])


class CreateLabResultRequest(BaseModel):
    patient_id: str
    test_name: str
    result_value: str
    unit: str
    reference_range: str = ""
    status: str = "completed"
    ordered_by: str = ""


def _result_dict(resp):
    return {
        "result_id": resp.result_id,
        "patient_id": resp.patient_id,
        "test_name": resp.test_name,
        "result_value": resp.result_value,
        "unit": resp.unit,
        "reference_range": resp.reference_range,
        "status": resp.status,
        "ordered_by": resp.ordered_by,
        "created_at": resp.created_at,
    }


@router.post("/", status_code=201)
async def create_lab_result(req: CreateLabResultRequest):
    try:
        resp = await clients.lab_result.CreateLabResult(
            lab_result_pb2.CreateLabResultRequest(
                patient_id=req.patient_id,
                test_name=req.test_name,
                result_value=req.result_value,
                unit=req.unit,
                reference_range=req.reference_range,
                status=req.status,
                ordered_by=req.ordered_by,
            )
        )
        return _result_dict(resp)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{result_id}")
async def get_lab_result(result_id: str):
    try:
        resp = await clients.lab_result.GetLabResult(
            lab_result_pb2.GetLabResultRequest(result_id=result_id)
        )
        if not resp.result_id:
            raise HTTPException(status_code=404, detail="Lab result not found")
        return _result_dict(resp)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/patient/{patient_id}")
async def list_patient_lab_results(patient_id: str, limit: int = 20):
    try:
        resp = await clients.lab_result.ListLabResults(
            lab_result_pb2.ListLabResultsRequest(patient_id=patient_id, limit=limit)
        )
        return [_result_dict(r) for r in resp.results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/patient/{patient_id}/stream")
async def stream_lab_results(patient_id: str):
    """SSE endpoint for real-time lab result updates."""

    async def event_generator():
        yield f"data: {json.dumps({'type': 'connected', 'patient_id': patient_id})}\n\n"
        # In production, this would listen to SQS/SNS events
        # For demo, we poll every 5 seconds
        last_count = 0
        for _ in range(60):  # Stream for 5 minutes max
            try:
                resp = await clients.lab_result.ListLabResults(
                    lab_result_pb2.ListLabResultsRequest(patient_id=patient_id, limit=5)
                )
                current_count = len(resp.results)
                if current_count > last_count:
                    for r in resp.results[:current_count - last_count]:
                        yield f"data: {json.dumps({'type': 'new_result', **_result_dict(r)})}\n\n"
                    last_count = current_count
                else:
                    yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
            except Exception:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Service unavailable'})}\n\n"
            await asyncio.sleep(5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
