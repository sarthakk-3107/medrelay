import uuid
import grpc
import logging
from services.ai_service.app.llm_client import call_openai, parse_json_response
from services.ai_service.app.prompts import (
    TRIAGE_SYSTEM_PROMPT, TRIAGE_USER_TEMPLATE,
    LAB_SUMMARY_SYSTEM_PROMPT, LAB_SUMMARY_USER_TEMPLATE,
    CLINICAL_NOTES_SYSTEM_PROMPT, CLINICAL_NOTES_USER_TEMPLATE,
)
from proto import ai_service_pb2, ai_service_pb2_grpc

logger = logging.getLogger("ai_service")

# ── Fallback responses when OpenAI is unavailable ──

TRIAGE_FALLBACK = {
    "urgency": "routine",
    "department": "General Medicine",
    "reasoning": "AI triage unavailable — defaulting to General Medicine for physician evaluation.",
    "recommended_doctor_specialty": "General Practitioner",
}

LAB_SUMMARY_FALLBACK = {
    "summary": "AI summary unavailable. Please review your results with your healthcare provider.",
    "overall_status": "attention_needed",
    "flagged": [],
}

CLINICAL_NOTES_FALLBACK = {
    "subjective": "",
    "objective": "",
    "assessment": "AI note generation unavailable.",
    "plan": "Please complete clinical notes manually.",
}


class AIServiceServicer(ai_service_pb2_grpc.AIServiceServicer):

    async def TriageSymptoms(self, request, context):
        logger.info(f"Triage request for patient {request.patient_id}: {request.symptoms[:80]}...")

        user_prompt = TRIAGE_USER_TEMPLATE.format(
            age=request.patient_age or "Unknown",
            gender=request.patient_gender or "Unknown",
            symptoms=request.symptoms,
        )

        llm_response = await call_openai(
            system_prompt=TRIAGE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        if llm_response.success:
            parsed = parse_json_response(llm_response.content)
            if parsed:
                logger.info(
                    f"Triage result: urgency={parsed['urgency']}, "
                    f"department={parsed['department']}"
                )
                return ai_service_pb2.TriageResponse(
                    urgency=parsed["urgency"],
                    department=parsed["department"],
                    reasoning=parsed["reasoning"],
                    recommended_doctor=parsed.get("recommended_doctor_specialty", ""),
                    triage_id=uuid.uuid4().hex[:12],
                )

        # Fallback
        logger.warning(f"Triage fallback triggered: {llm_response.error}")
        return ai_service_pb2.TriageResponse(
            urgency=TRIAGE_FALLBACK["urgency"],
            department=TRIAGE_FALLBACK["department"],
            reasoning=TRIAGE_FALLBACK["reasoning"],
            recommended_doctor=TRIAGE_FALLBACK["recommended_doctor_specialty"],
            triage_id=uuid.uuid4().hex[:12],
        )

    async def SummarizeLabResults(self, request, context):
        logger.info(f"Lab summary request for patient {request.patient_id}, {len(request.results)} results")

        # Format lab results into readable text
        results_text = ""
        for r in request.results:
            results_text += (
                f"- {r.test_name}: {r.result_value} {r.unit} "
                f"(reference: {r.reference_range}, status: {r.status})\n"
            )

        user_prompt = LAB_SUMMARY_USER_TEMPLATE.format(results=results_text)

        llm_response = await call_openai(
            system_prompt=LAB_SUMMARY_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,
        )

        if llm_response.success:
            parsed = parse_json_response(llm_response.content)
            if parsed:
                flagged = [
                    ai_service_pb2.FlaggedResult(
                        test_name=f["test_name"],
                        concern=f["concern"],
                        severity=f["severity"],
                    )
                    for f in parsed.get("flagged", [])
                ]
                return ai_service_pb2.SummarizeLabResponse(
                    summary=parsed["summary"],
                    flagged=flagged,
                    overall_status=parsed["overall_status"],
                )

        # Fallback
        logger.warning(f"Lab summary fallback triggered: {llm_response.error}")
        return ai_service_pb2.SummarizeLabResponse(
            summary=LAB_SUMMARY_FALLBACK["summary"],
            flagged=[],
            overall_status=LAB_SUMMARY_FALLBACK["overall_status"],
        )

    async def GenerateClinicalNotes(self, request, context):
        logger.info(f"Clinical notes request for appointment {request.appointment_id}")

        user_prompt = CLINICAL_NOTES_USER_TEMPLATE.format(
            visit_type=request.visit_type or "General",
            doctor_name=request.doctor_name,
            raw_notes=request.raw_notes,
        )

        llm_response = await call_openai(
            system_prompt=CLINICAL_NOTES_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
        )

        if llm_response.success:
            parsed = parse_json_response(llm_response.content)
            if parsed:
                full_note = (
                    f"SUBJECTIVE:\n{parsed['subjective']}\n\n"
                    f"OBJECTIVE:\n{parsed['objective']}\n\n"
                    f"ASSESSMENT:\n{parsed['assessment']}\n\n"
                    f"PLAN:\n{parsed['plan']}"
                )
                return ai_service_pb2.ClinicalNotesResponse(
                    note_id=uuid.uuid4().hex[:12],
                    subjective=parsed["subjective"],
                    objective=parsed["objective"],
                    assessment=parsed["assessment"],
                    plan=parsed["plan"],
                    full_note=full_note,
                )

        # Fallback
        logger.warning(f"Clinical notes fallback triggered: {llm_response.error}")
        fb = CLINICAL_NOTES_FALLBACK
        return ai_service_pb2.ClinicalNotesResponse(
            note_id=uuid.uuid4().hex[:12],
            subjective=fb["subjective"],
            objective=fb["objective"],
            assessment=fb["assessment"],
            plan=fb["plan"],
            full_note=f"ASSESSMENT:\n{fb['assessment']}\n\nPLAN:\n{fb['plan']}",
        )
