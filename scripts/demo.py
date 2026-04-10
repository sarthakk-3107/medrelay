#!/usr/bin/env python3
"""
MedRelay API Demo — Tests ALL endpoints including AI features.

Usage:
    python scripts/demo.py

Make sure:
    1. All services are running: docker-compose up --build
    2. OPENAI_API_KEY is set in .env file
"""

import httpx
import json
import sys
import time

BASE_URL = "http://localhost:8000"
BOLD = "\033[1m"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"


def log(emoji, msg):
    print(f"  {emoji}  {msg}")


def section(title):
    print(f"\n{BOLD}{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}{RESET}\n")


def main():
    client = httpx.Client(base_url=BASE_URL, timeout=60)

    # ── Health Check ──
    section("1. Health Check")
    resp = client.get("/health")
    assert resp.status_code == 200
    log("✅", f"Gateway healthy: {resp.json()}")

    # ── Auth ──
    section("2. Authentication")
    resp = client.post("/auth/login", json={
        "email": "doctor@medrelay.com",
        "password": "demo123",
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    log("🔑", f"JWT token obtained: {token[:40]}...")
    headers = {"Authorization": f"Bearer {token}"}

    # ── Create Patient ──
    section("3. Create Patient")
    resp = client.post("/patients/", json={
        "first_name": "Jane",
        "last_name": "Doe",
        "date_of_birth": "1990-03-15",
        "email": "jane.doe@example.com",
        "phone": "+12025551234",
        "insurance_id": "INS-ABC123",
    }, headers=headers)
    assert resp.status_code == 201
    patient = resp.json()
    patient_id = patient["patient_id"]
    log("🧑‍⚕️", f"Created patient: {patient['first_name']} {patient['last_name']}")
    log("🆔", f"Patient ID: {patient_id}")

    # ── Get Patient ──
    section("4. Get Patient")
    resp = client.get(f"/patients/{patient_id}", headers=headers)
    assert resp.status_code == 200
    log("📋", f"Retrieved: {resp.json()['first_name']} {resp.json()['last_name']}")

    # ── Search Patients ──
    section("5. Search Patients")
    resp = client.get("/patients/search/?q=Jane&limit=5", headers=headers)
    assert resp.status_code == 200
    log("🔍", f"Found {len(resp.json())} patient(s) matching 'Jane'")

    # ═══════════════════════════════════════════════════
    #   AI FEATURE 1: SYMPTOM TRIAGE
    # ═══════════════════════════════════════════════════
    section(f"6. {CYAN}AI Symptom Triage{RESET}")
    print(f"  {YELLOW}Sending symptoms to GPT-4o for triage routing...{RESET}\n")

    resp = client.post("/ai/triage", json={
        "patient_id": patient_id,
        "symptoms": "Severe chest pain radiating to left arm, shortness of breath, profuse sweating, nausea for the past 30 minutes",
        "patient_age": "55",
        "patient_gender": "Male",
    }, headers=headers)
    assert resp.status_code == 200
    triage = resp.json()
    log("🚨", f"Urgency:    {BOLD}{triage['urgency'].upper()}{RESET}")
    log("🏥", f"Department: {BOLD}{triage['department']}{RESET}")
    log("💡", f"Reasoning:  {triage['reasoning']}")
    log("👨‍⚕️", f"Specialist: {triage['recommended_doctor']}")

    # ── Schedule Appointment (SAGA) using AI triage department ──
    section("7. Schedule Appointment (SAGA + AI Triage)")
    print(f"  {YELLOW}Using AI triage result to auto-route to {triage['department']}...{RESET}")
    print(f"    Step 1: Verify patient exists")
    print(f"    Step 2: Check insurance eligibility → hold")
    print(f"    Step 3: Reserve time slot")
    print(f"    Step 4: Create billing pre-auth")
    print(f"    Step 5: Confirm appointment\n")

    resp = client.post("/appointments/schedule", json={
        "patient_id": patient_id,
        "doctor_name": f"Dr. Specialist ({triage['recommended_doctor']})",
        "department": triage["department"],
        "scheduled_at": "2026-06-15T10:00:00",
        "reason": f"AI Triage: {triage['urgency']} - {triage['reasoning'][:80]}",
        "insurance_id": "INS-ABC123",
    }, headers=headers)
    assert resp.status_code == 201
    saga_result = resp.json()
    log("✅", f"SAGA completed: {saga_result['saga_id']}")
    log("📅", f"Appointment: {json.dumps(saga_result['appointment'], indent=2)}")

    appointment_id = saga_result["appointment"].get("appointment_id", "appt-demo")

    # ── Create Lab Results ──
    section("8. Create Lab Results")
    lab_tests = [
        {"test_name": "Complete Blood Count", "result_value": "14.2", "unit": "g/dL",
         "reference_range": "12.0-17.5", "status": "completed", "ordered_by": "Dr. Smith"},
        {"test_name": "Blood Glucose (Fasting)", "result_value": "142", "unit": "mg/dL",
         "reference_range": "70-100", "status": "completed", "ordered_by": "Dr. Smith"},
        {"test_name": "Total Cholesterol", "result_value": "265", "unit": "mg/dL",
         "reference_range": "<200", "status": "completed", "ordered_by": "Dr. Smith"},
        {"test_name": "Troponin I", "result_value": "0.08", "unit": "ng/mL",
         "reference_range": "<0.04", "status": "completed", "ordered_by": "Dr. Smith"},
        {"test_name": "TSH", "result_value": "2.1", "unit": "mIU/L",
         "reference_range": "0.4-4.0", "status": "completed", "ordered_by": "Dr. Smith"},
    ]
    for test in lab_tests:
        resp = client.post("/lab-results/", json={"patient_id": patient_id, **test}, headers=headers)
        assert resp.status_code == 201
        lab = resp.json()
        flag = "⚠️ " if test["test_name"] in ["Blood Glucose (Fasting)", "Total Cholesterol", "Troponin I"] else "✅"
        log(flag, f"{lab['test_name']}: {lab['result_value']} {lab['unit']} (ref: {test['reference_range']})")

    # ═══════════════════════════════════════════════════
    #   AI FEATURE 2: LAB RESULT SUMMARIZER
    # ═══════════════════════════════════════════════════
    section(f"9. {CYAN}AI Lab Result Summary{RESET}")
    print(f"  {YELLOW}Sending 5 lab results to GPT-4o for patient-friendly summary...{RESET}\n")

    resp = client.post("/ai/summarize-labs", json={
        "patient_id": patient_id,
        "results": lab_tests,
    }, headers=headers)
    assert resp.status_code == 200
    summary = resp.json()
    log("📊", f"Overall Status: {BOLD}{summary['overall_status'].upper()}{RESET}")
    log("📝", f"Summary:\n\n      {summary['summary']}\n")
    if summary["flagged"]:
        log("🚩", "Flagged Results:")
        for f in summary["flagged"]:
            log("  ", f"  - {f['test_name']} ({f['severity']}): {f['concern']}")

    # ═══════════════════════════════════════════════════
    #   AI FEATURE 3: CLINICAL NOTES (SOAP)
    # ═══════════════════════════════════════════════════
    section(f"10. {CYAN}AI Clinical Notes Generator{RESET}")
    print(f"  {YELLOW}Sending raw doctor notes to GPT-4o for SOAP structuring...{RESET}\n")

    raw_notes = """
    Patient presents with chest pain since this morning. Pain is 7/10, crushing quality,
    radiating to left arm. Associated with diaphoresis and dyspnea. No prior cardiac history.
    Family history: father had MI at age 58.

    Vitals: BP 158/95, HR 102, SpO2 96% on RA, Temp 98.6F, RR 22.
    ECG: ST elevation in leads II, III, aVF. Troponin elevated at 0.08.
    Lung sounds: clear bilateral. Heart: regular rate, no murmurs.

    Impression: Acute STEMI, inferior wall. High risk presentation.
    Plan: Activate cath lab, aspirin 325mg, heparin drip, morphine PRN,
    cardiology consult stat. NPO. Continuous telemetry monitoring.
    """

    resp = client.post("/ai/clinical-notes", json={
        "patient_id": patient_id,
        "appointment_id": appointment_id,
        "doctor_name": "Dr. Smith",
        "raw_notes": raw_notes,
        "visit_type": "Emergency",
    }, headers=headers)
    assert resp.status_code == 200
    notes = resp.json()
    log("📋", f"Note ID: {notes['note_id']}")
    print(f"\n{BOLD}      -- SOAP Note --{RESET}")
    print(f"\n      {BOLD}SUBJECTIVE:{RESET}")
    print(f"      {notes['soap_note']['subjective']}")
    print(f"\n      {BOLD}OBJECTIVE:{RESET}")
    print(f"      {notes['soap_note']['objective']}")
    print(f"\n      {BOLD}ASSESSMENT:{RESET}")
    print(f"      {notes['soap_note']['assessment']}")
    print(f"\n      {BOLD}PLAN:{RESET}")
    print(f"      {notes['soap_note']['plan']}")

    # ── Verify Insurance ──
    section("11. Verify Insurance Eligibility")
    resp = client.post("/billing/verify-eligibility", json={
        "patient_id": patient_id,
        "insurance_id": "INS-ABC123",
    }, headers=headers)
    assert resp.status_code == 200
    elig = resp.json()
    log("💳", f"Eligible: {elig['eligible']}, Plan: {elig['plan_name']}")

    # ── Observability ──
    section("12. Distributed Tracing & Rate Limiting")
    resp = client.get(f"/patients/{patient_id}", headers=headers)
    log("🔗", f"X-Trace-ID: {resp.headers.get('X-Trace-ID', 'N/A')}")
    log("⏱️ ", f"X-Response-Time: {resp.headers.get('X-Response-Time', 'N/A')}")
    log("🚦", f"X-RateLimit-Remaining: {resp.headers.get('X-RateLimit-Remaining', 'N/A')}")

    # ── Summary ──
    print(f"\n{BOLD}{GREEN}{'='*60}")
    print(f"  ALL TESTS PASSED (including AI features) ✅")
    print(f"{'='*60}{RESET}\n")
    print(f"  Gateway:       {BASE_URL}")
    print(f"  Swagger Docs:  {BASE_URL}/docs")
    print(f"  Patient ID:    {patient_id}")
    print(f"  AI Triage:     {triage['urgency']} -> {triage['department']}")
    print(f"  Lab Summary:   {summary['overall_status']}")
    print(f"  SOAP Note:     {notes['note_id']}")
    print()


if __name__ == "__main__":
    try:
        main()
    except httpx.ConnectError:
        print(f"\n{RED}ERROR: Cannot connect to {BASE_URL}")
        print(f"Make sure services are running: docker-compose up --build{RESET}\n")
        sys.exit(1)
    except AssertionError as e:
        print(f"\n{RED}TEST FAILED: {e}{RESET}\n")
        sys.exit(1)
