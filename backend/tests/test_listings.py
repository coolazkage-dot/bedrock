LISTING = {"title": "3-bed house", "kind": "house", "town": "Harare", "lat": -17.8, "lng": 31.0,
           "price_usd": 70000, "size_m2": 250, "bedrooms": 3, "contact": "agent@x.com"}


def ids(response):
    return [x["id"] for x in response.json()]


def test_listings_flow(client, make_user, admin_headers):
    agent, homeowner = make_user("ag@x.com", "agent"), make_user("h@x.com", "homeowner")

    assert client.post("/listings", json=LISTING, headers=homeowner).status_code == 403
    wrong_hemisphere = {**LISTING, "lat": 17.8}
    assert client.post("/listings", json=wrong_hemisphere, headers=agent).status_code == 422

    lid = client.post("/listings", json=LISTING, headers=agent).json()["id"]
    assert lid not in ids(client.get("/listings"))                       # hidden until verified
    assert lid in ids(client.get("/listings/mine", headers=agent))

    assert client.post(f"/listings/{lid}/verify", headers=agent).status_code == 403
    assert client.post(f"/listings/{lid}/verify", headers=admin_headers).json()["verified"] is True

    matching = {"kind": "house", "max_price": 80000, "town": "Harare"}
    assert lid in ids(client.get("/listings", params=matching))
    assert lid not in ids(client.get("/listings", params={"max_price": 1000}))


def test_demo_seed_is_flagged_and_admin_only(client, admin_headers):
    assert client.post("/admin/seed-demo").status_code == 401
    assert client.post("/admin/seed-demo", headers=admin_headers).json()["seeded"] == 12

    demo = [x for x in client.get("/listings", params={"limit": 200}).json() if x["is_demo"]]
    assert len(demo) == 12
    assert all(not x["verified"] for x in demo)
