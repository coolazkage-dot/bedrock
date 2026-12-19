"""Two workspaces: customer and professional, quotations, and verification."""


def test_two_dashboards_navigation(client, make_user, make_pro):
    customer = make_user("cu1@x.com", "homeowner")
    builder = make_pro("bu1@x.com", "builder")
    architect = make_pro("ar1@x.com", "architect")
    agent = make_pro("ag1@x.com", "agent")

    assert "Find land" in client.get("/dashboard", headers=customer).json()["nav"]
    assert client.get("/dashboard", headers=architect).json()["nav"][0] == "BEDROCK Architect"
    assert client.get("/dashboard", headers=agent).json()["nav"][0] == "BEDROCK Land"
    assert client.get("/dashboard", headers=builder).json()["nav"][0] == "Project management"
    assert client.get("/dashboard", headers=builder).json()["verification"][0]["status"] == ["registered account"]

    no_category = {"email": "bad@x.com", "password": "correct-horse", "workspace": "professional"}
    assert client.post("/auth/register", json=no_category).status_code == 422


def test_enquiry_quote_flow_and_privacy(client, make_user, make_pro):
    customer, other = make_user("cu2@x.com", "homeowner"), make_user("cu3@x.com", "homeowner")
    builder, architect = make_pro("bu2@x.com", "builder"), make_pro("ar2@x.com", "architect")
    request = {"category": "builder", "message": "Build a 3 bed house"}

    assert client.post("/enquiries", json=request, headers=builder).status_code == 403   # wrong workspace
    assert client.get("/pro/enquiries", headers=customer).status_code == 403
    eid = client.post("/enquiries", json=request, headers=customer).json()["id"]

    visible = lambda headers: [e["id"] for e in client.get("/pro/enquiries", headers=headers).json()]  # noqa: E731
    assert eid in visible(builder)
    assert eid not in visible(architect)                                                 # architect is not a builder
    assert "email" not in str(client.get("/pro/enquiries", headers=builder).json())

    quote_url = f"/pro/enquiries/{eid}/quote"
    assert client.post(quote_url, json={"amount_usd": 50000}, headers=architect).status_code == 404
    assert client.post(quote_url, json={"amount_usd": 50000, "note": "ok"}, headers=builder).status_code == 201

    quotes = client.get(f"/enquiries/{eid}/quotes", headers=customer).json()
    assert quotes[0]["amount_usd"] == 50000
    assert quotes[0]["verification"] == ["registered account"]
    assert client.get(f"/enquiries/{eid}/quotes", headers=other).status_code == 404


def test_switching_workspaces_and_verification(client, make_user, admin_headers):
    customer = make_user("cu4@x.com", "homeowner")
    assert client.post("/auth/switch", json={"workspace": "professional"}, headers=customer).status_code == 403
    assert client.post("/me/professional", params={"category": "architect"}, headers=customer).status_code == 201

    token = client.post("/auth/switch", json={"workspace": "professional"}, headers=customer).json()["access_token"]
    pro = {"Authorization": "Bearer " + token}
    assert client.get("/dashboard", headers=pro).json()["workspace"] == "professional"
    assert client.get("/pro/enquiries", headers=pro).status_code == 200
    assert client.get("/pro/enquiries", headers=customer).status_code == 403            # old token is still customer

    uid = client.get("/me", headers=customer).json()["id"]
    verify = f"/admin/pro-roles/{uid}/architect/verify"
    assert client.post(verify, json={"status": "identity"}, headers=pro).status_code == 403
    assert client.post(verify, json={"status": "magic"}, headers=admin_headers).status_code == 422
    assert client.post(verify, json={"status": "identity"}, headers=admin_headers).json()["verified"] == ["identity"]
