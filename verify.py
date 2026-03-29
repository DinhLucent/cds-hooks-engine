import subprocess
import time
import requests
import sys

def run_tests():
    print("Starting server on port 8082...")
    # Start server in background
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.main:app", "--port", "8082"],
        stdout=subprocess.PIPE, 
        stderr=subprocess.PIPE
    )
    time.sleep(3) # Wait for startup
    
    try:
        print("Testing /cds-services...")
        response = requests.get("http://localhost:8082/cds-services")
        assert response.status_code == 200
        print("✓ Discovery success")
        
        print("Testing /cds-services/vte-prophylaxis (Missing)...")
        vte_missing_request = {
            "hook": "patient-view",
            "hookInstance": "56789",
            "context": {"patientId": "smart-123"},
            "prefetch": {
                "medications": {
                    "resourceType": "Bundle",
                    "entry": [{"resource": {"resourceType": "MedicationRequest", "medicationCodeableConcept": {"text": "Aspirin 81mg PO"}}}]
                }
            }
        }
        response = requests.post("http://localhost:8082/cds-services/vte-prophylaxis", json=vte_missing_request)
        assert response.status_code == 200
        data = response.json()
        assert len(data["cards"]) > 0
        assert "Missing VTE Prophylaxis" in data["cards"][0]["summary"]
        print("✓ VTE Prophylaxis (Missing) success")

        print("Testing /cds-services/vte-prophylaxis (Present)...")
        vte_present_request = {
            "hook": "patient-view",
            "hookInstance": "56789",
            "context": {"patientId": "smart-123"},
            "prefetch": {
                "medications": {
                    "resourceType": "Bundle",
                    "entry": [{"resource": {"resourceType": "MedicationRequest", "medicationCodeableConcept": {"text": "Enoxaparin 40mg SC"}}}]
                }
            }
        }
        response = requests.post("http://localhost:8082/cds-services/vte-prophylaxis", json=vte_present_request)
        assert response.status_code == 200
        data = response.json()
        assert len(data["cards"]) == 0
        print("✓ VTE Prophylaxis (Present) success")

        print("\nAll verification tests passed!")
    finally:
        print("Shutting down test server.")
        process.terminate()

if __name__ == "__main__":
    run_tests()
