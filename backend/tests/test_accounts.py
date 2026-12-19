"""Tests for the account system: signup, login, profile, preferences, roles, workspaces, onboarding, logout, privacy."""
import os, tempfile
os.environ.setdefault("BEDROCK_DB_URL", "sqlite:///" + tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from app import app
from bedrock.database import SessionLocal as Session_
from bedrock.models import User
from bedrock.security import hash_password as hash_pw
c = TestClient(app)
PW = "correct-horse"

def signup(email, username, types, **kw):
    body = {"first_name": "Tendai", "last_name": "Moyo", "username": username, "email": email, "phone": "+263 77 123 4567", "password": PW,
            "confirm_password": PW, "country": "Zimbabwe", "province": "Harare", "city": "Harare", "account_types": types, "accept_terms": True, **kw}
    return c.post("/auth/register", json=body)
def login(who, remember=False):
    r = c.post("/auth/login", json={"identifier": who, "password": PW, "remember": remember}); assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}
def err(r): return r.json()["detail"]
def admin2():
    with Session_() as s:
        if not s.query(User).filter_by(email="adm2@x.com").first(): s.add(User(email="adm2@x.com", pw=hash_pw(PW), role="administrator")); s.commit()
    return login("adm2@x.com")

def test_customer_registration_and_login_by_email_or_username():
    r = signup("cust1@x.com", "cust_one", ["homeowner", "property_buyer"]); assert r.status_code == 201, r.text
    d = r.json(); assert d["workspace"] == "customer" and d["onboarding"] == "customer" and d["next"].startswith("onboarding.html")
    h1, h2 = login("cust1@x.com"), login("CUST_ONE")           # email, and username (case-insensitive)
    me = c.get("/me", headers=h2).json()
    assert me["email"] == "cust1@x.com" and me["username"] == "cust_one" and me["workspace"] == "customer" and me["can_switch_to"] == ["customer"]
    assert c.get("/users/profile", headers=h1).json()["city"] == "Harare"
def test_professional_registration_is_not_verified():
    r = signup("arch1@x.com", "arch_one", ["architect", "interior_designer"]); assert r.status_code == 201, r.text
    assert r.json()["workspace"] == "professional" and r.json()["onboarding"] == "professional"
    h = login("arch1@x.com")
    dash = c.get("/dashboard", headers=h).json()
    assert dash["workspace"] == "professional" and dash["nav"][0] == "BEDROCK Architect" and dash["can_switch_to"] == ["customer", "professional"]
    assert all(v["status"] == ["registered account"] for v in dash["verification"]) and len(dash["verification"]) == 2
def test_duplicate_email_and_username_rejected():
    assert signup("dup1@x.com", "dup_one", ["homeowner"]).status_code == 201
    r = signup("DUP1@x.com", "dup_other", ["homeowner"]); assert r.status_code == 409 and err(r)["field"] == "email"
    r = signup("dup2@x.com", "Dup_One", ["homeowner"]); assert r.status_code == 409 and err(r)["field"] == "username"
    assert err(signup("dup3@x.com", "admin", ["homeowner"]))["field"] == "username"
def test_signup_validation_messages():
    cases = [({"first_name": ""}, "first_name"), ({"username": "a!"}, "username"), ({"phone": "abc"}, "phone"), ({"confirm_password": "nope"}, "confirm_password"),
             ({"accept_terms": False}, "accept_terms"), ({"province": ""}, "province"), ({"account_types": []}, "account_types"), ({"account_types": ["wizard"]}, "account_types")]
    for extra, field in cases:
        r = signup(f"v_{field}@x.com", extra.get("username", "v_user"), ["homeowner"], **{k: x for k, x in extra.items() if k != "username"}); assert r.status_code == 422 and err(r)["field"] == field, (field, r.text)
    assert signup("bad-email", "v_user", ["homeowner"]).status_code == 422
    assert c.post("/auth/register", json={"email": "s@x.com", "password": "short", "account_types": ["homeowner"]}).status_code == 422
def test_invalid_login_and_old_style_login_still_work():
    signup("lg1@x.com", "lg_one", ["homeowner"])
    for who, pw in (("lg1@x.com", "wrong-pass1"), ("nobody_here", PW), ("", PW)):
        assert c.post("/auth/login", json={"identifier": who, "password": pw}).status_code == 401
    assert c.post("/auth/login", json={"email": "lg1@x.com", "password": PW}).status_code == 200  # the old request shape
def test_remember_me_lengthens_session():
    signup("rm1@x.com", "rm_one", ["homeowner"])
    assert c.post("/auth/login", json={"identifier": "rm_one", "password": PW}).json()["expires_in"] == 3600
    assert c.post("/auth/login", json={"identifier": "rm_one", "password": PW, "remember": True}).json()["expires_in"] == 30 * 86400
def test_profile_update_persists_and_validates():
    signup("pf1@x.com", "pf_one", ["homeowner"]); signup("pf2@x.com", "pf_two", ["homeowner"]); h = login("pf1@x.com")
    r = c.patch("/users/profile", json={"bio": "I am building in Marondera.", "city": "Marondera", "phone": "0772 000 111", "comm_methods": ["email", "whatsapp"]}, headers=h)
    assert r.status_code == 200 and r.json()["city"] == "Marondera"
    p = c.get("/users/profile", headers=login("pf_one")).json()   # fresh sign-in still sees it: it is in the database
    assert p["bio"].startswith("I am building") and p["comm_methods"] == ["email", "whatsapp"]
    assert c.patch("/users/profile", json={"username": "pf_two"}, headers=h).status_code == 409
    assert c.patch("/users/profile", json={"username": "New.Name"}, headers=h).json()["username"] == "new.name"
    assert err(c.patch("/users/profile", json={"phone": "x"}, headers=h))["field"] == "phone"
    assert err(c.patch("/users/profile", json={"nonsense": 1}, headers=h))["field"] == "nonsense"
    tiny = "data:image/png;base64,iVBORw0KGgo="
    assert c.patch("/users/profile", json={"avatar": tiny}, headers=h).json()["avatar"] == tiny
    assert c.patch("/users/profile", json={"avatar": "http://evil/x.png"}, headers=h).status_code == 422
    assert c.patch("/users/profile", json={"avatar": ""}, headers=h).json()["avatar"] == ""
def test_preferences_and_notifications_persist_with_zimbabwe_defaults():
    signup("pr1@x.com", "pr_one", ["homeowner"]); h = login("pr1@x.com")
    d = c.get("/users/preferences", headers=h).json()
    assert (d["country"], d["currency"], d["units"], d["language"], d["timezone"], d["theme"]) == ("Zimbabwe", "USD", "metric", "en", "Africa/Harare", "system")
    assert c.patch("/users/preferences", json={"theme": "dark", "accent": "gold", "density": "compact", "reduced_motion": True, "currency": "ZWG"}, headers=h).status_code == 200
    d = c.get("/users/preferences", headers=login("pr_one")).json()
    assert d["theme"] == "dark" and d["accent"] == "gold" and d["density"] == "compact" and d["reduced_motion"] is True and d["currency"] == "ZWG"
    assert c.patch("/users/preferences", json={"theme": "neon"}, headers=h).status_code == 422
    assert "coming soon" in err(c.patch("/users/preferences", json={"language": "sn"}, headers=h))["message"]
    n = c.get("/users/notifications", headers=h).json(); assert n["marketing"] is False and n["messages"] is True and len(n) == 8
    assert c.patch("/users/notifications", json={"marketing": True, "messages": False}, headers=h).json()["marketing"] is True
    assert c.get("/users/notifications", headers=login("pr_one")).json()["messages"] is False
def test_roles_selection_and_workspace_switching():
    signup("rl1@x.com", "rl_one", ["homeowner"]); h = login("rl1@x.com")
    assert c.post("/auth/switch", json={"workspace": "professional"}, headers=h).status_code == 403   # no professional role yet
    assert c.get("/users/professional-profile", headers=h).status_code == 403
    r = c.put("/users/roles", json={"account_types": ["homeowner", "contractor", "property_developer"]}, headers=h); assert r.status_code == 200
    assert set(r.json()["selected"]) == {"homeowner", "contractor", "property_developer"}
    t = c.post("/auth/switch", json={"workspace": "professional"}, headers=h).json()["access_token"]; ph = {"Authorization": "Bearer " + t}
    assert c.get("/dashboard", headers=ph).json()["workspace"] == "professional" and c.get("/me", headers=ph).json()["workspace"] == "professional"
    assert c.get("/pro/enquiries", headers=ph).status_code == 200 and c.get("/pro/enquiries", headers=h).status_code == 403
    assert c.put("/users/roles", json={"account_types": []}, headers=h).status_code == 422
    assert c.put("/users/roles", json={"account_types": ["homeowner"]}, headers=h).status_code == 200      # unverified pro roles can be removed
    assert c.post("/auth/switch", json={"workspace": "professional"}, headers=h).status_code == 403
def test_verified_role_cannot_be_dropped_and_edits_reset_verification():
    signup("vr1@x.com", "vr_one", ["architect"]); h = login("vr1@x.com"); uid = c.get("/me", headers=h).json()["id"]
    r = c.patch("/users/professional-profile", json={"registration_body": "ZIA", "registration_number": "A-123", "business_name": "Moyo Studio"}, headers=h).json()
    assert r["verification"][0]["steps"]["registration"] == "submitted" and r["verification"][0]["steps"]["identity"] == "not_submitted"   # submitted, NOT verified
    a = admin2(); assert c.post(f"/admin/pro-roles/{uid}/architect/verify", json={"status": "registration"}, headers=a).status_code == 200
    r = c.get("/users/professional-profile", headers=h).json(); assert r["verification"][0]["steps"]["registration"] == "verified" and "registration" in r["verification"][0]["status"]
    assert c.put("/users/roles", json={"account_types": ["homeowner"]}, headers=h).status_code == 409
    r = c.patch("/users/professional-profile", json={"registration_number": "A-999"}, headers=h).json()
    assert r["reset_verification"] == ["registration"] and r["verification"][0]["steps"]["registration"] == "submitted"
def test_professional_profile_fields_and_validation():
    signup("pp1@x.com", "pp_one", ["contractor"]); h = login("pp1@x.com")
    body = {"services": ["House construction"], "service_areas": ["Harare", "Mashonaland East"], "experience_years": 8, "availability": "limited",
            "qualifications": [{"title": "National Diploma in Building", "institution": "Harare Polytechnic", "year": 2012}],
            "portfolio": [{"title": "3-bed house", "description": "Completed 2024", "url": "https://example.com/x", "image": ""}], "website": "https://example.com"}
    r = c.patch("/users/professional-profile", json=body, headers=h).json()["profile"]
    assert r["experience_years"] == 8 and r["availability"] == "limited" and r["qualifications"][0]["year"] == 2012 and len(r["portfolio"]) == 1
    assert c.get("/users/professional-profile", headers=login("pp_one")).json()["profile"]["service_areas"] == ["Harare", "Mashonaland East"]
    assert c.patch("/users/professional-profile", json={"experience_years": 200}, headers=h).status_code == 422
    assert c.patch("/users/professional-profile", json={"website": "javascript:alert(1)"}, headers=h).status_code == 422
    assert c.patch("/users/professional-profile", json={"availability": "maybe"}, headers=h).status_code == 422
def test_onboarding_saved_in_backend_and_skippable():
    signup("ob1@x.com", "ob_one", ["homeowner", "architect"]); h = login("ob1@x.com")
    assert c.get("/users/onboarding", headers=h).json() == {"customer": "pending", "professional": "pending"}
    assert c.put("/users/onboarding/customer", json={"data": {"intent": "build", "budget": "50-100k"}, "step": 1}, headers=h).json()["state"] == "started"
    r = c.put("/users/onboarding/customer", json={"data": {"owns_land": "yes"}, "step": 2, "completed": True}, headers=h).json()
    assert r["state"] == "done" and r["data"] == {"intent": "build", "budget": "50-100k", "owns_land": "yes"}      # steps merge
    assert c.get("/users/onboarding/customer", headers=login("ob_one")).json()["data"]["intent"] == "build"
    assert c.put("/users/onboarding/professional", json={"skipped": True}, headers=h).json()["state"] == "skipped"
    assert c.get("/users/onboarding", headers=h).json() == {"customer": "done", "professional": "skipped"}
    cu = login("cust1@x.com"); assert c.get("/users/onboarding", headers=cu).json()["professional"] == "not_applicable" and c.get("/users/onboarding/professional", headers=cu).status_code == 403
def test_logout_revokes_token():
    signup("lo1@x.com", "lo_one", ["homeowner"]); h = login("lo_one"); other = login("lo_one")
    assert c.get("/me", headers=h).status_code == 200
    assert c.post("/auth/logout", headers=h).json() == {"ok": True}
    assert c.get("/me", headers=h).status_code == 401 and c.get("/users/profile", headers=h).status_code == 401
    assert c.get("/me", headers=other).status_code == 200                    # only the token that signed out is revoked
    assert c.post("/auth/logout").json() == {"ok": True}                    # harmless without a token
def test_password_email_and_deletion_request():
    signup("ac1@x.com", "ac_one", ["homeowner"]); signup("ac2@x.com", "ac_two", ["homeowner"]); h = login("ac_one"); old = login("ac_one")
    a = c.get("/users/account", headers=h).json(); assert a["status"] == "active" and a["created_at"].endswith("Z") and a["email"] == "ac1@x.com"
    assert c.post("/users/account/password", json={"current_password": "nope-nope1", "new_password": "brand-new-pass"}, headers=h).status_code == 403
    assert c.post("/users/account/password", json={"current_password": PW, "new_password": "short"}, headers=h).status_code == 422
    r = c.post("/users/account/password", json={"current_password": PW, "new_password": "brand-new-pass"}, headers=h); assert r.status_code == 200
    fresh = {"Authorization": "Bearer " + r.json()["access_token"]}
    assert c.get("/me", headers=fresh).status_code == 200 and c.get("/me", headers=old).status_code == 401   # other sessions signed out
    assert c.post("/auth/login", json={"identifier": "ac_one", "password": PW}).status_code == 401
    assert c.post("/auth/login", json={"identifier": "ac_one", "password": "brand-new-pass"}).status_code == 200
    assert c.post("/users/account/email", json={"new_email": "ac2@x.com", "password": "brand-new-pass"}, headers=fresh).status_code == 409
    assert c.post("/users/account/email", json={"new_email": "ac1@x.com", "password": "wrong-pass1"}, headers=fresh).status_code == 403
    assert c.post("/users/account/email", json={"new_email": "ac1-new@x.com", "password": "brand-new-pass"}, headers=fresh).json()["email"] == "ac1-new@x.com"
    assert c.post("/users/account/delete-request", json={"password": "wrong-pass1"}, headers=fresh).status_code == 403
    assert c.post("/users/account/delete-request", json={"password": "brand-new-pass", "reason": "testing"}, headers=fresh).json()["status"] == "deletion_requested"
    assert c.get("/users/account", headers=fresh).json()["status"] == "deletion_requested" and c.get("/me", headers=fresh).status_code == 200  # nothing deleted
    assert c.delete("/users/account/delete-request", headers=fresh).json()["status"] == "active"
def test_privacy_settings_control_public_profile():
    signup("pv1@x.com", "pv_one", ["architect"]); signup("pv2@x.com", "pv_two", ["homeowner"]); h, other = login("pv_one"), login("pv_two")
    c.patch("/users/profile", json={"bio": "Hello"}, headers=h); c.patch("/users/professional-profile", json={"portfolio": [{"title": "Villa", "description": "", "url": "", "image": ""}]}, headers=h)
    pub = c.get("/users/public/pv_one").json()
    assert pub["display_name"] and "email" not in pub and "phone" not in pub and pub["professional"]["portfolio"][0]["title"] == "Villa"
    assert pub["professional"]["categories"][0]["verified_steps"] == []                      # nothing claims verification
    c.patch("/users/preferences", json={"show_email": True, "portfolio_visibility": "members"}, headers=h)
    assert c.get("/users/public/pv_one").json()["email"] == "pv1@x.com" and c.get("/users/public/pv_one").json()["professional"]["portfolio"] == []
    assert c.get("/users/public/pv_one", headers=other).json()["professional"]["portfolio"][0]["title"] == "Villa"
    c.patch("/users/preferences", json={"profile_visibility": "members"}, headers=h)
    assert c.get("/users/public/pv_one").status_code == 404 and c.get("/users/public/pv_one", headers=other).status_code == 200
    c.patch("/users/preferences", json={"profile_visibility": "private"}, headers=h)
    assert c.get("/users/public/pv_one", headers=other).status_code == 404 and c.get("/users/public/pv_one", headers=h).status_code == 200
def test_support_messages_reach_administrator_only():
    signup("su1@x.com", "su_one", ["homeowner"]); h = login("su_one")
    assert c.post("/users/support", json={"kind": "problem", "subject": "Map", "message": "The map does not load"}, headers=h).status_code == 201
    assert c.post("/users/support", json={"kind": "rant", "message": "hello there"}, headers=h).status_code == 422
    assert c.get("/admin/support", headers=h).status_code == 403
    assert any(m["message"] == "The map does not load" for m in c.get("/admin/support", headers=admin2()).json())
def test_meta_options_public_and_complete():
    o = c.get("/meta/options").json(); assert len(o["account_types"]) == 14 and "Harare" in o["provinces"] and o["currencies"] == ["USD", "ZWG"]
def test_legacy_account_without_profile_still_works():
    assert c.post("/auth/register", json={"email": "old@x.com", "password": PW, "workspace": "professional", "category": "builder"}).status_code == 201   # old-style signup
    h = {"Authorization": "Bearer " + c.post("/auth/login", json={"email": "old@x.com", "password": PW}).json()["access_token"]}
    me = c.get("/me", headers=h).json(); assert me["role"] == "contractor" and me["account_types"] == ["contractor"] and me["username"] is None
    assert c.get("/users/preferences", headers=h).json()["currency"] == "USD" and c.get("/users/professional-profile", headers=h).status_code == 200
    assert c.patch("/users/profile", json={"username": "old_timer"}, headers=h).json()["username"] == "old_timer"

def test_forgot_and_reset_password(monkeypatch):
    import bedrock.accounts.routes_reset as rr
    sent = []; monkeypatch.setattr(rr, "email_is_configured", lambda: True)
    monkeypatch.setattr(rr, "send_reset_link", lambda email, link: sent.append((email, link)) or True)
    signup("fp1@x.com", "fp_one", ["homeowner"]); old = login("fp_one")
    a = c.post("/auth/forgot-password", json={"identifier": "fp_one"}); b = c.post("/auth/forgot-password", json={"identifier": "nobody@nowhere.com"})
    assert a.status_code == b.status_code == 200 and a.json() == b.json()           # same answer: no account enumeration
    assert "token" not in a.text and len(sent) == 1 and sent[0][0] == "fp1@x.com"
    tok = sent[0][1].split("token=")[1]
    assert c.post("/auth/reset-password", json={"token": "x" * 20, "new_password": "another-pass1"}).status_code == 400
    assert c.post("/auth/reset-password", json={"token": tok, "new_password": "short"}).status_code == 422
    assert c.post("/auth/reset-password", json={"token": tok, "new_password": "another-pass1"}).status_code == 200
    assert c.post("/auth/reset-password", json={"token": tok, "new_password": "third-pass-12"}).status_code == 400   # single use
    assert c.get("/me", headers=old).status_code == 401                                                              # old sessions signed out
    assert c.post("/auth/login", json={"identifier": "fp_one", "password": "another-pass1"}).status_code == 200


def test_password_reset_is_not_issued_without_email_delivery(monkeypatch):
    import bedrock.accounts.routes_reset as rr
    from bedrock.accounts.models import PasswordReset
    from bedrock.database import SessionLocal
    from bedrock.models import User
    from sqlalchemy import select
    monkeypatch.setattr(rr, "email_is_configured", lambda: False)
    signup("no-mail@x.com", "no_mail_user", ["homeowner"])
    response = c.post("/auth/forgot-password", json={"identifier": "no_mail_user"})
    assert response.status_code == 200
    assert response.json()["ok"] is True
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "no-mail@x.com"))
        assert db.query(PasswordReset).filter_by(user_id=user.id).count() == 0
