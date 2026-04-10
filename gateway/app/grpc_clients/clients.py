import os
from grpc import aio
from proto import patient_pb2, patient_pb2_grpc
from proto import appointment_pb2, appointment_pb2_grpc
from proto import lab_result_pb2, lab_result_pb2_grpc
from proto import billing_pb2, billing_pb2_grpc

PATIENT_HOST = os.getenv("PATIENT_SERVICE_HOST", "patient_records:50051")
APPOINTMENT_HOST = os.getenv("APPOINTMENT_SERVICE_HOST", "appointments:50052")
LAB_RESULT_HOST = os.getenv("LAB_RESULT_SERVICE_HOST", "lab_results:50053")
BILLING_HOST = os.getenv("BILLING_SERVICE_HOST", "billing:50054")


class ServiceClients:
    """Manages gRPC channel connections to downstream services."""

    def __init__(self):
        self._channels = {}

    async def start(self):
        self._channels = {
            "patient": aio.insecure_channel(PATIENT_HOST),
            "appointment": aio.insecure_channel(APPOINTMENT_HOST),
            "lab_result": aio.insecure_channel(LAB_RESULT_HOST),
            "billing": aio.insecure_channel(BILLING_HOST),
        }

    async def stop(self):
        for channel in self._channels.values():
            await channel.close()

    @property
    def patient(self):
        return patient_pb2_grpc.PatientServiceStub(self._channels["patient"])

    @property
    def appointment(self):
        return appointment_pb2_grpc.AppointmentServiceStub(self._channels["appointment"])

    @property
    def lab_result(self):
        return lab_result_pb2_grpc.LabResultServiceStub(self._channels["lab_result"])

    @property
    def billing(self):
        return billing_pb2_grpc.BillingServiceStub(self._channels["billing"])


clients = ServiceClients()
