from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uvicorn
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="CDS Hooks Engine", version="1.0")

# --- Models ---

class CdsService(BaseModel):
    id: str
    hook: str
    title: str
    description: str
    prefetch: Optional[Dict[str, str]] = None

class DiscoveryResponse(BaseModel):
    services: List[CdsService]

class CdsRequest(BaseModel):
    hook: str
    hookInstance: str
    fhirServer: Optional[str] = None
    fhirAuthorization: Optional[Dict[str, Any]] = None
    context: Dict[str, Any]
    prefetch: Optional[Dict[str, Any]] = None

class Suggestion(BaseModel):
    label: str
    uuid: Optional[str] = None
    actions: Optional[List[Dict[str, Any]]] = None

class Link(BaseModel):
    label: str
    url: str
    type: str # absolute or smart

class Card(BaseModel):
    summary: str
    detail: Optional[str] = None
    indicator: str # info, warning, critical
    source: Dict[str, str]
    suggestions: Optional[List[Suggestion]] = None
    selectionBehavior: Optional[str] = None
    links: Optional[List[Link]] = None

class CdsResponse(BaseModel):
    cards: List[Card]

# --- Services Definitions ---

SERVICES = [
    CdsService(
        id="patient-view-greeter",
        hook="patient-view",
        title="Patient View Greeter",
        description="A simple service that greets the provider when opening a patient record.",
        prefetch={
            "patient": "Patient/{{context.patientId}}"
        }
    ),
    CdsService(
        id="antibiotic-stewardship",
        hook="order-select",
        title="Antibiotic Stewardship",
        description="Analyzes medication orders for redundant or high-risk antibiotic combinations.",
        prefetch={
            "patient": "Patient/{{context.patientId}}",
            "medications": "MedicationRequest?patient={{context.patientId}}&status=active"
        }
    ),
    CdsService(
        id="vte-prophylaxis",
        hook="patient-view",
        title="VTE Prophylaxis Assessment",
        description="Evaluates if a hospitalized patient has active orders for Venous Thromboembolism (VTE) prophylaxis.",
        prefetch={
            "patient": "Patient/{{context.patientId}}",
            "medications": "MedicationRequest?patient={{context.patientId}}&status=active"
        }
    )
]

# --- Endpoints ---

@app.get("/cds-services", response_model=DiscoveryResponse)
async def discovery():
    return DiscoveryResponse(services=SERVICES)

@app.post("/cds-services/patient-view-greeter", response_model=CdsResponse)
async def patient_view_greeter(request: CdsRequest):
    logger.info(f"Received CDS Request for patient: {request.context.get('patientId')}")
    
    patient_id = request.context.get("patientId", "unknown")
    patient_name = "Patient"
    
    # Extract name from prefetch if available
    prefetch = request.prefetch or {}
    patient_resource = prefetch.get("patient")
    if patient_resource and "name" in patient_resource:
        names = patient_resource.get("name", [])
        if names:
            patient_name = names[0].get("given", ["Patient"])[0]

    return CdsResponse(
        cards=[
            Card(
                summary=f"Hello, {patient_name}!",
                detail="This is a automated greeting from the CDS Hooks Engine.",
                indicator="info",
                source={"label": "CDS Hooks Engine", "url": "https://github.com/DinhLucent/cds-hooks-engine"},
                links=[
                    Link(label="View Patient Record", url=f"{request.fhirServer or ''}/Patient/{patient_id}", type="absolute")
                ]
            )
        ]
    )

@app.post("/cds-services/antibiotic-stewardship", response_model=CdsResponse)
async def antibiotic_stewardship(request: CdsRequest):
    logger.info(f"Analyzing antibiotic stewardship for patient: {request.context.get('patientId')}")
    
    cards = []
    prefetch = request.prefetch or {}
    medications = prefetch.get("medications", {})
    
    # Extract entries from SearchSet Bundle
    active_meds = []
    if isinstance(medications, dict) and medications.get("resourceType") == "Bundle":
        for entry in medications.get("entry", []):
            resource = entry.get("resource", {})
            if resource.get("resourceType") == "MedicationRequest":
                # Extract code or text
                med_code = ""
                cd = resource.get("medicationCodeableConcept", {})
                if "coding" in cd:
                    med_code = cd["coding"][0].get("display", "").lower()
                elif "text" in cd:
                    med_code = cd["text"].lower()
                
                if med_code:
                    active_meds.append(med_code)

    # Simplified Redundancy Logic: Broad Spectrum Overlap
    redundant_pairs = [
        ("meropenem", "piperacillin"),
        ("imipenem", "piperacillin"),
        ("vancomycin", "linezolid")
    ]
    
    overlap_pair = None
    broad_spectrum_overlap = False
    
    # Check for actual pairs
    for p1, p2 in redundant_pairs:
        matches = [m for m in active_meds if p1 in m or p2 in m]
        # Check if we have at least one of each
        has_p1 = any(p1 in m for m in active_meds)
        has_p2 = any(p2 in m for m in active_meds)
        
        if has_p1 and has_p2:
            broad_spectrum_overlap = True
            overlap_pair = (p1, p2)
            break

    if broad_spectrum_overlap:
        cards.append(Card(
            summary="Redundant Antibiotic Coverage Detected",
            detail=f"Patient appears to be receiving both {overlap_pair[0].capitalize()} and {overlap_pair[1].capitalize()}. Consider narrowing therapy based on cultures.",
            indicator="warning",
            source={"label": "Antigravity Stewardship Engine", "url": "https://github.com/DinhLucent/cds-hooks-engine"},
            links=[
                Link(label="View Antibiotic Guidelines", url="https://www.cdc.gov/antibiotic-use/core-elements/hospital.html", type="absolute")
            ]
        ))

    return CdsResponse(cards=cards)

@app.post("/cds-services/vte-prophylaxis", response_model=CdsResponse)
async def vte_prophylaxis(request: CdsRequest):
    logger.info(f"Analyzing VTE Prophylaxis for patient: {request.context.get('patientId')}")
    
    cards = []
    prefetch = request.prefetch or {}
    medications = prefetch.get("medications", {})
    
    # Extract entries from SearchSet Bundle
    active_meds = []
    if isinstance(medications, dict) and medications.get("resourceType") == "Bundle":
        for entry in medications.get("entry", []):
            resource = entry.get("resource", {})
            if resource.get("resourceType") == "MedicationRequest":
                med_code = ""
                cd = resource.get("medicationCodeableConcept", {})
                if "coding" in cd:
                    med_code = cd["coding"][0].get("display", "").lower()
                elif "text" in cd:
                    med_code = cd["text"].lower()
                
                if med_code:
                    active_meds.append(med_code)

    # VTE Prophylaxis drugs
    vte_meds = ["heparin", "enoxaparin", "dalteparin", "fondaparinux", "apixaban", "rivaroxaban"]
    
    has_vte_prophylaxis = False
    for m in active_meds:
        if any(vte_drug in m for vte_drug in vte_meds):
            has_vte_prophylaxis = True
            break

    if not has_vte_prophylaxis:
        cards.append(Card(
            summary="Missing VTE Prophylaxis",
            detail="Patient does not have active orders for DVT/VTE prophylaxis (e.g., Heparin, Enoxaparin). Consider prescribing if clinically indicated.",
            indicator="info",
            source={"label": "Antigravity VTE Engine", "url": "https://github.com/DinhLucent/cds-hooks-engine"},
            links=[
                Link(label="View VTE Guidelines", url="https://www.cdc.gov/ncbddd/dvt/index.html", type="absolute")
            ]
        ))

    return CdsResponse(cards=cards)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8081)
