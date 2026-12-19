from bedrock.security import hash_password, verify_password


def test_password_hash_not_plaintext():
    hashed = hash_password("secret-pass")
    assert "secret-pass" not in hashed
    assert verify_password("secret-pass", hashed)
    assert not verify_password("nope", hashed)


def test_auth_errors(client, make_user):
    make_user("a@x.com", "homeowner")
    assert client.post("/auth/login", json={"email": "a@x.com", "password": "wrong-pass1"}).status_code == 401
    assert client.post("/auth/register", json={"email": "a@x.com", "password": "correct-horse"}).status_code == 409
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_cannot_self_register_admin(client):
    body = {"email": "z@x.com", "password": "correct-horse", "role": "administrator"}
    assert client.post("/auth/register", json=body).status_code == 422


def test_malformed_password_hash_is_rejected_safely():
    for malformed in ("", "not-a-hash", "aa$bb", "zz$" + "00" * 64, "00" * 16 + "$" + "00" * 63):
        assert verify_password("any-password", malformed) is False
    assert verify_password(None, "not-a-hash") is False


def test_security_headers_are_present(client):
    response = client.get("/")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "frame-ancestors 'none'" in response.headers.get("content-security-policy", "")


def test_login_attempts_are_throttled_per_identifier(client):
    from bedrock.rate_limit import reset_rate_limits_for_tests
    reset_rate_limits_for_tests()
    payload = {"email": "rate-limit-user@example.test", "password": "incorrect-password"}
    for _ in range(8):
        assert client.post("/auth/login", json=payload).status_code == 401
    blocked = client.post("/auth/login", json=payload)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0
    reset_rate_limits_for_tests()
