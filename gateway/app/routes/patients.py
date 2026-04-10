from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from gateway.app.grpc_clients.clients import clients
from proto import patient_pb2

router = APIRouter(prefix="/patients", tags=["patients"])


class CreatePatientRequest(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: str
    email: str
    phone: str
    insurance_id: str = ""


class UpdatePatientRequest(BaseModel):
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    phone: str = ""


def _patient_dict(resp):
    return {
        "patient_id": resp.patient_id,
        "first_name": resp.first_name,
        "last_name": resp.last_name,
        "date_of_birth": resp.date_of_birth,
        "email": resp.email,
        "phone": resp.phone,
        "insurance_id": resp.insurance_id,
        "created_at": resp.created_at,
    }


@router.post("/", status_code=201)
async def create_patient(req: CreatePatientRequest):
    try:
        resp = await clients.patient.CreatePatient(
            patient_pb2.CreatePatientRequest(
                first_name=req.first_name,
                last_name=req.last_name,
                date_of_birth=req.date_of_birth,
                email=req.email,
                phone=req.phone,
                insurance_id=req.insurance_id,
            )
        )
        return _patient_dict(resp)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{patient_id}")
async def get_patient(patient_id: str):
    try:
        resp = await clients.patient.GetPatient(
            patient_pb2.GetPatientRequest(patient_id=patient_id)
        )
        if not resp.patient_id:
            raise HTTPException(status_code=404, detail="Patient not found")
        return _patient_dict(resp)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{patient_id}")
async def update_patient(patient_id: str, req: UpdatePatientRequest):
    try:
        resp = await clients.patient.UpdatePatient(
            patient_pb2.UpdatePatientRequest(
                patient_id=patient_id,
                first_name=req.first_name,
                last_name=req.last_name,
                email=req.email,
                phone=req.phone,
            )
        )
        if not resp.patient_id:
            raise HTTPException(status_code=404, detail="Patient not found")
        return _patient_dict(resp)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search/")
async def search_patients(q: str, limit: int = 10):
    try:
        resp = await clients.patient.SearchPatients(
            patient_pb2.SearchPatientsRequest(query=q, limit=limit)
        )
        return [_patient_dict(p) for p in resp.patients]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
