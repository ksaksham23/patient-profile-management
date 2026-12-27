import pytest


def add(api, headers, mrn, **extra):
    data = {"mrn": mrn, "full_name": f"Patient {mrn}", "date_of_birth": "1990-01-01"} | extra
    response = api.post("/patients", json=data, headers=headers)
    assert response.status_code == 201
    return response.json()


def mrns(api, headers, **params):
    response = api.get("/patients", params=params, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(body["items"])
    return [item["mrn"] for item in body["items"]]


@pytest.fixture
def clinic(api, admin, clinician):
    first = add(api, clinician, "MRN-1", blood_group="A+", allergies="Latex")
    add(api, clinician, "MRN-2", blood_group="A+")
    gone = add(api, clinician, "MRN-3", blood_group="O-", allergies="Penicillin")
    note = {"summary": "Private clinical text"}
    url = f"/patients/{first['id']}/notes"
    assert api.post(url, json=note, headers=clinician).status_code == 201
    assert api.delete(f"/patients/{gone['id']}", headers=admin).status_code == 204


def test_stats_need_sign_in(api):
    assert api.get("/stats").status_code == 401


def test_stats_count_patients_and_notes(api, clinician, clinic):
    stats = api.get("/stats", headers=clinician).json()
    assert (stats["active_patients"], stats["archived_patients"], stats["visit_notes"]) == (2, 1, 1)
    assert stats["blood_groups"] == {"A+": 2}
    assert stats["activity_last_7_days"] == {"create": 3, "add_note": 1, "archive": 1}
    assert stats["recent_activity"] is None


def test_only_admin_sees_who_did_what(api, admin, clinic):
    response = api.get("/stats", headers=admin)
    recent = response.json()["recent_activity"]
    assert [event["action"] for event in recent][:2] == ["archive", "add_note"]
    assert set(recent[0]) == {"user_name", "action", "mrn", "created_at"}
    assert "Patient MRN" not in response.text
    assert "Private clinical text" not in response.text


def test_filters(api, clinician, clinic):
    assert mrns(api, clinician) == ["MRN-1", "MRN-2"]
    assert mrns(api, clinician, blood_group="A+") == ["MRN-1", "MRN-2"]
    assert mrns(api, clinician, blood_group="O-") == []
    assert mrns(api, clinician, has_allergies="true") == ["MRN-1"]
    assert mrns(api, clinician, has_allergies="false") == ["MRN-2"]
    assert mrns(api, clinician, blood_group="A+", has_allergies="true", q="mrn-1") == ["MRN-1"]


def test_only_admin_lists_archived(api, admin, clinician, clinic):
    assert api.get("/patients?archived=true", headers=clinician).status_code == 403
    assert mrns(api, admin, archived="true") == ["MRN-3"]


def test_unknown_blood_group_is_refused(api, clinician):
    response = api.get("/patients", params={"blood_group": "Z+"}, headers=clinician)
    assert response.status_code == 422
