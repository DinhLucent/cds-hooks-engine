from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_discovery():
    response = client.get("/cds-services")
    assert response.status_code == 200
    data = response.json()
    assert "services" in data
    assert len(data["services"]) > 0
    assert data["services"][0]["id"] == "patient-view-greeter"

def test_patient_view_greeter():
    request_data = {
        "hook": "patient-view",
        "hookInstance": "12345",
        "context": {
            "patientId": "smart-123"
        },
        "prefetch": {
            "patient": {
                "resourceType": "Patient",
                "name": [{"given": ["John"]}]
            }
        }
    }
    response = client.post("/cds-services/patient-view-greeter", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert "cards" in data
    assert len(data["cards"]) > 0
    assert "Hello, John!" in data["cards"][0]["summary"]

def test_antibiotic_stewardship_redundant():
    request_data = {
        "hook": "order-select",
        "hookInstance": "56789",
        "context": {"patientId": "smart-123"},
        "prefetch": {
            "medications": {
                "resourceType": "Bundle",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "MedicationRequest",
                            "medicationCodeableConcept": {"text": "Meropenem 500mg IV"}
                        }
                    },
                    {
                        "resource": {
                            "resourceType": "MedicationRequest",
                            "medicationCodeableConcept": {"text": "Piperacillin/Tazobactam 4.5g IV"}
                        }
                    }
                ]
            }
        }
    }
    response = client.post("/cds-services/antibiotic-stewardship", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert len(data["cards"]) > 0
    assert "Redundant Antibiotic Coverage" in data["cards"][0]["summary"]

def test_antibiotic_stewardship_no_redundancy():
    request_data = {
        "hook": "order-select",
        "hookInstance": "56789",
        "context": {"patientId": "smart-123"},
        "prefetch": {
            "medications": {
                "resourceType": "Bundle",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "MedicationRequest",
                            "medicationCodeableConcept": {"text": "Amoxicillin 500mg PO"}
                        }
                    }
                ]
            }
        }
    }
    response = client.post("/cds-services/antibiotic-stewardship", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert len(data["cards"]) == 0

def test_vte_prophylaxis_missing():
    request_data = {
        "hook": "patient-view",
        "hookInstance": "56789",
        "context": {"patientId": "smart-123"},
        "prefetch": {
            "medications": {
                "resourceType": "Bundle",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "MedicationRequest",
                            "medicationCodeableConcept": {"text": "Aspirin 81mg PO"}
                        }
                    }
                ]
            }
        }
    }
    response = client.post("/cds-services/vte-prophylaxis", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert len(data["cards"]) > 0
    assert "Missing VTE Prophylaxis" in data["cards"][0]["summary"]

def test_vte_prophylaxis_present():
    request_data = {
        "hook": "patient-view",
        "hookInstance": "56789",
        "context": {"patientId": "smart-123"},
        "prefetch": {
            "medications": {
                "resourceType": "Bundle",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "MedicationRequest",
                            "medicationCodeableConcept": {"text": "Enoxaparin 40mg SC"}
                        }
                    }
                ]
            }
        }
    }
    response = client.post("/cds-services/vte-prophylaxis", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert len(data["cards"]) == 0
