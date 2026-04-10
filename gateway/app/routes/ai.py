import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from grpc import aio
from proto import ai_service_pb2, ai_service_pb2_grpc

router = APIRouter(prefix="/ai", tags=["ai"])

AI_SERVICE_HOST = os.getenv("AI_SERVICE_HOST", "ai_service:50055")


class TriageRequest(BaseModel):
    patient_id: str
    symptoms: str
    patient_age: str = ""
    patient_gender: str = ""


class LabSummaryRequest(BaseModel):
    patient_id: str
    results: list[dict]  # [{test_name, result_value, unit, reference_range, status}]


class ClinicalNotesRequest(BaseModel):
    patient_id: str
    appointment_id: str
    doctor_name: str
    raw_notes: str
    visit_type: str = "General"


@router.post("/triage")
async def triage_symptoms(req: TriageRequest):
    """AI-powered symptom triage — routes patient to the correct department."""
    try:
        async with aio.insecure_channel(AI_SERVICE_HOST) as channel:
            stub = ai_service_pb2_grpc.AIServiceStub(channel)
            resp = await stub.TriageSymptoms(
                ai_service_pb2.TriageRequest(
                    patient_id=req.patient_id,
                    symptoms=req.symptoms,
                    patient_age=req.patient_age,
                    patient_gender=req.patient_gender,
                )
            )
            return {
                "triage_id": resp.triage_id,
                "urgency": resp.urgency,
                "department": resp.department,
                "reasoning": resp.reasoning,
                "recommended_doctor": resp.recommended_doctor,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI triage error: {str(e)}")


@router.post("/summarize-labs")
async def summarize_lab_results(req: LabSummaryRequest):
    """AI-powered lab result summarization in plain English."""
    try:
        lab_entries = [
            ai_service_pb2.LabResultEntry(
                test_name=r.get("test_name", ""),
                result_value=r.get("result_value", ""),
                unit=r.get("unit", ""),
                reference_range=r.get("reference_range", ""),
                status=r.get("status", "completed"),
            )
            for r in req.results
        ]

        async with aio.insecure_channel(AI_SERVICE_HOST) as channel:
            stub = ai_service_pb2_grpc.AIServiceStub(channel)
            resp = await stub.SummarizeLabResults(
                ai_service_pb2.SummarizeLabRequest(
                    patient_id=req.patient_id,
                    results=lab_entries,
                )
            )
            return {
                "summary": resp.summary,
                "overall_status": resp.overall_status,
                "flagged": [
                    {"test_name": f.test_name, "concern": f.concern, "severity": f.severity}
                    for f in resp.flagged
                ],
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI summary error: {str(e)}")


@router.post("/clinical-notes")
async def generate_clinical_notes(req: ClinicalNotesRequest):
    """AI-powered SOAP note generation from raw doctor notes."""
    try:
        async with aio.insecure_channel(AI_SERVICE_HOST) as channel:
            stub = ai_service_pb2_grpc.AIServiceStub(channel)
            resp = await stub.GenerateClinicalNotes(
                ai_service_pb2.ClinicalNotesRequest(
                    patient_id=req.patient_id,
                    appointment_id=req.appointment_id,
                    doctor_name=req.doctor_name,
                    raw_notes=req.raw_notes,
                    visit_type=req.visit_type,
                )
            )
            return {
                "note_id": resp.note_id,
                "soap_note": {
                    "subjective": resp.subjective,
                    "objective": resp.objective,
                    "assessment": resp.assessment,
                    "plan": resp.plan,
                },
                "full_note": resp.full_note,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI clinical notes error: {str(e)}")
