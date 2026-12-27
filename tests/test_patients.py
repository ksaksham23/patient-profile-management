from datetime import timedelta

import pytest
from app.database import SessionLocal, utc_now
from app.models import VisitNote
from sqlalchemy import func, select


def test_create_read_and_update(api, clinician, patient, patient_data):
    url = f"/patients/{patient['id']}"
    assert api.get(url, headers=clinician).json() == patient
    change = patient_data | {"phone": "020 7946 0001", "allergies": "Latex"}
    assert api.put(url, json=change, headers=clinician).status_code == 200
    saved = api.get(url, headers=clinician).json()
    assert (saved["phone"], saved["allergies"]) == ("020 7946 0001", "Latex")


def test_duplicate_mrn_is_refused_ignoring_case(api, clinician, patient, patient_data):
    response = api.post("/patients", json=patient_data | {"mrn": "mrn-1"}, headers=clinician)
    assert response.status_code == 409


def test_update_cannot_take_another_mrn(api, clinician, patient, patient_data):
    other = api.post("/patients", json=patient_data | {"mrn": "MRN-2"}, headers=clinician).json()
    url = f"/patients/{other['id']}"
    assert api.put(url, json=patient_data, headers=clinician).status_code == 409
    assert api.get(url, headers=clinician).json()["mrn"] == "MRN-2"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("date_of_birth", (utc_now() + timedelta(days=2)).date().isoformat()),
        ("full_name", "   "),
        ("full_name", "bad\x00name"),
        ("mrn", ""),
        ("mrn", None),
        ("blood_group", "Z+"),
    ],
)
def test_invalid_patient_names_the_field(api, clinician, patient_data, field, value):
    response = api.post("/patients", json=patient_data | {field: value}, headers=clinician)
    assert response.status_code == 422
    assert [error["field"] for error in response.json()["detail"]] == [field]


def test_update_refuses_invalid_data(api, clinician, patient):
    response = api.put(f"/patients/{patient['id']}", json={"mrn": "MRN-1"}, headers=clinician)
    assert response.status_code == 422


def test_blank_optional_fields_become_null(api, clinician, patient_data):
    body = patient_data | {"gender": "", "phone": " ", "blood_group": ""}
    created = api.post("/patients", json=body, headers=clinician).json()
    assert created["gender"] is created["phone"] is created["blood_group"] is None


def test_unknown_patient_is_404(api, admin, patient_data):
    note = {"summary": "Text"}
    assert api.get("/patients/99", headers=admin).status_code == 404
    assert api.put("/patients/99", json=patient_data, headers=admin).status_code == 404
    assert api.delete("/patients/99", headers=admin).status_code == 404
    assert api.get("/patients/99/notes", headers=admin).status_code == 404
    assert api.post("/patients/99/notes", json=note, headers=admin).status_code == 404
    assert api.get("/patients/99/audit", headers=admin).status_code == 404


def test_oversized_id_is_not_a_server_error(api, clinician):
    assert api.get("/patients/99999999999999", headers=clinician).status_code == 422


def test_search_and_pagination(api, clinician, patient_data):
    for number, name in enumerate(["Amelia Hart", "Bo Hartley", "Cy 100%"], start=1):
        body = patient_data | {"mrn": f"MRN-{number}", "full_name": name}
        api.post("/patients", json=body, headers=clinician)

    def search(**params):
        return api.get("/patients", params=params, headers=clinician).json()

    assert [p["full_name"] for p in search(q="hART")["items"]] == ["Amelia Hart", "Bo Hartley"]
    assert [p["mrn"] for p in search(q="mrn-3")["items"]] == ["MRN-3"]
    assert search(q="%")["total"] == 1  # a wildcard is treated as plain text
    assert search(q="nobody") == {"items": [], "total": 0}
    second = search(limit=1, offset=1)
    assert (second["total"], second["items"][0]["full_name"]) == (3, "Bo Hartley")
    assert api.get("/patients?limit=101", headers=clinician).status_code == 422


def test_notes_are_ordered_and_server_stamped(api, clinician, patient):
    url = f"/patients/{patient['id']}/notes"
    forged = {"author_id": 999, "author_name": "Forged", "created_at": "2001-01-01T00:00:00Z"}
    for summary in ("First", "Second", "Third"):
        response = api.post(url, json={"summary": summary} | forged, headers=clinician)
        assert response.status_code == 201
    notes = api.get(url, headers=clinician).json()
    assert [note["summary"] for note in notes] == ["First", "Second", "Third"]
    assert {note["author_name"] for note in notes} == {"Test clinician"}
    assert all(note["created_at"].startswith(str(utc_now().year)) for note in notes)


def test_blank_note_is_refused(api, clinician, patient):
    url = f"/patients/{patient['id']}/notes"
    assert api.post(url, json={"summary": " "}, headers=clinician).status_code == 422


def test_notes_cannot_be_changed(api, admin, clinician, patient):
    url = f"/patients/{patient['id']}/notes"
    note = api.post(url, json={"summary": "Original"}, headers=clinician).json()
    for method in ("PUT", "PATCH", "DELETE"):
        assert api.request(method, url, headers=admin).status_code == 405
        assert api.request(method, f"{url}/{note['id']}", headers=admin).status_code == 404


def test_clinician_cannot_archive(api, clinician, patient):
    url = f"/patients/{patient['id']}"
    assert api.delete(url, headers=clinician).status_code == 403
    assert api.get(url, headers=clinician).status_code == 200


def test_archive_hides_patient_but_keeps_notes(api, admin, clinician, patient, patient_data):
    url = f"/patients/{patient['id']}"
    api.post(f"{url}/notes", json={"summary": "Keep me"}, headers=clinician)
    assert api.delete(url, headers=admin).status_code == 204
    assert api.get(url, headers=admin).status_code == 404
    assert api.put(url, json=patient_data, headers=admin).status_code == 404
    assert api.get(f"{url}/notes", headers=admin).status_code == 404
    assert api.get("/patients", headers=admin).json()["total"] == 0
    assert api.post("/patients", json=patient_data, headers=admin).status_code == 409
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(VisitNote)) == 1


def test_audit_trail(api, admin, clinician, patient, patient_data):
    url = f"/patients/{patient['id']}"
    api.get(url, headers=clinician)
    api.put(url, json=patient_data, headers=clinician)
    api.post(f"{url}/notes", json={"summary": "Private text"}, headers=clinician)
    api.get(f"{url}/notes", headers=clinician)
    api.delete(url, headers=admin)
    assert api.get(f"{url}/audit", headers=clinician).status_code == 403
    response = api.get(f"{url}/audit", headers=admin)
    actions = [event["action"] for event in response.json()]
    assert actions == ["archive", "view_notes", "add_note", "update", "view", "create"]
    assert response.json()[0]["user_name"] == "Test admin"
    assert "Private text" not in response.text


def test_failed_change_leaves_no_audit_row(api, admin, patient, patient_data):
    api.post("/patients", json=patient_data, headers=admin)
    audit = api.get(f"/patients/{patient['id']}/audit", headers=admin).json()
    assert [event["action"] for event in audit] == ["create"]
