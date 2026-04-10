"""
Locust load testing for MedRelay API Gateway.

Run with:
    locust -f tests/load/locustfile.py --host=http://localhost:8000

Web UI: http://localhost:8089
"""

from locust import HttpUser, task, between, events
import random
import string
import json


def random_string(length=8):
    return "".join(random.choices(string.ascii_lowercase, k=length))


def random_phone():
    return f"+1{random.randint(2000000000, 9999999999)}"


class MedRelayUser(HttpUser):
    wait_time = between(0.5, 2)
    patient_ids = []
    appointment_ids = []

    def on_start(self):
        """Create a patient on startup so we have data to work with."""
        resp = self.client.post("/patients/", json={
            "first_name": random_string(),
            "last_name": random_string(),
            "date_of_birth": f"199{random.randint(0,9)}-0{random.randint(1,9)}-{random.randint(10,28)}",
            "email": f"{random_string()}@test.com",
            "phone": random_phone(),
            "insurance_id": f"INS-{random_string(6).upper()}",
        })
        if resp.status_code == 201:
            data = resp.json()
            self.patient_ids.append(data["patient_id"])

    @task(3)
    def create_patient(self):
        resp = self.client.post("/patients/", json={
            "first_name": random_string(),
            "last_name": random_string(),
            "date_of_birth": "1990-05-15",
            "email": f"{random_string()}@test.com",
            "phone": random_phone(),
            "insurance_id": f"INS-{random_string(6).upper()}",
        })
        if resp.status_code == 201:
            self.patient_ids.append(resp.json()["patient_id"])

    @task(5)
    def get_patient(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        self.client.get(f"/patients/{patient_id}")

    @task(2)
    def search_patients(self):
        self.client.get(f"/patients/search/?q={random_string(3)}&limit=5")

    @task(3)
    def schedule_appointment(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        doctors = ["Dr. Smith", "Dr. Johnson", "Dr. Williams", "Dr. Brown", "Dr. Davis"]
        departments = ["Cardiology", "Orthopedics", "General", "Neurology", "Pediatrics"]

        resp = self.client.post("/appointments/schedule", json={
            "patient_id": patient_id,
            "doctor_name": random.choice(doctors),
            "department": random.choice(departments),
            "scheduled_at": f"2026-0{random.randint(1,9)}-{random.randint(10,28)}T{random.randint(8,17)}:00:00",
            "reason": "Annual checkup",
            "insurance_id": f"INS-{random_string(6).upper()}",
        })
        if resp.status_code == 201:
            data = resp.json()
            appt = data.get("appointment", {})
            if appt.get("appointment_id"):
                self.appointment_ids.append(appt["appointment_id"])

    @task(4)
    def list_appointments(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        self.client.get(f"/appointments/patient/{patient_id}")

    @task(2)
    def create_lab_result(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        tests = [
            ("Complete Blood Count", "14.2", "g/dL", "12.0-17.5"),
            ("Blood Glucose", "95", "mg/dL", "70-100"),
            ("Cholesterol", "185", "mg/dL", "<200"),
            ("TSH", "2.1", "mIU/L", "0.4-4.0"),
            ("Hemoglobin A1c", "5.4", "%", "<5.7"),
        ]
        test = random.choice(tests)
        self.client.post("/lab-results/", json={
            "patient_id": patient_id,
            "test_name": test[0],
            "result_value": test[1],
            "unit": test[2],
            "reference_range": test[3],
            "status": "completed",
            "ordered_by": "Dr. Smith",
        })

    @task(3)
    def list_lab_results(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        self.client.get(f"/lab-results/patient/{patient_id}")

    @task(1)
    def verify_insurance(self):
        if not self.patient_ids:
            return
        patient_id = random.choice(self.patient_ids)
        self.client.post("/billing/verify-eligibility", json={
            "patient_id": patient_id,
            "insurance_id": f"INS-{random_string(6).upper()}",
        })

    @task(5)
    def health_check(self):
        self.client.get("/health")
