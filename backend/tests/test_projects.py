def test_role_and_project_isolation(client, make_user):
    owner, other, contractor = (make_user("o@x.com", "homeowner"),
                                make_user("p@x.com", "homeowner"),
                                make_user("k@x.com", "contractor"))
    new_project = {"name": "House", "town": "Harare"}

    assert client.post("/projects", json=new_project, headers=contractor).status_code == 403
    pid = client.post("/projects", json=new_project, headers=owner).json()["id"]

    assert client.get(f"/projects/{pid}", headers=other).status_code == 404
    assert client.get("/projects", headers=other).json() == []

    contractor_id = client.get("/me", headers=contractor).json()["id"]
    assert client.post(f"/projects/{pid}/members/{contractor_id}", headers=other).status_code == 404
    assert client.post(f"/projects/{pid}/members/{contractor_id}", headers=owner).status_code == 201
    assert client.get(f"/projects/{pid}", headers=contractor).status_code == 200
