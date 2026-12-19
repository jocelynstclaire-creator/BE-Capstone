import json
import os
import urllib.error
import urllib.request
import uuid

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5001")


def request_json(method: str, path: str, body: dict | None = None, token: str | None = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def main():
    suffix = uuid.uuid4().hex[:6]
    user_a = f"sec_a_{suffix}"
    user_b = f"sec_b_{suffix}"
    password = "password123"

    # 1. Register & login User A and User B
    for username in (user_a, user_b):
        status, _ = request_json("POST", "/auth/register", {"username": username, "password": password})
        assert status == 201, f"Expected 201 registering {username}, got {status}"

    status_a, login_a = request_json("POST", "/auth/login", {"username": user_a, "password": password})
    status_b, login_b = request_json("POST", "/auth/login", {"username": user_b, "password": password})
    assert status_a == 200 and status_b == 200
    token_a = login_a["access_token"]
    token_b = login_b["access_token"]

    # 2. Verify /profile/security diagnostic endpoint
    sec_status, sec_body = request_json("GET", "/profile/security", token=token_a)
    assert sec_status == 200 and "iat" in sec_body and sec_body["role"] == "researcher"

    # 3. Verify User A isolation + field smuggling protection
    _, prof_a_before = request_json("GET", "/profile", token=token_a)
    new_a = f"alice_{suffix}"
    patch_a_status, prof_a_after = request_json(
        "PATCH",
        "/profile",
        {"username": new_a, "role": "admin", "password": "hacked"},
        token=token_a,
    )
    assert patch_a_status == 200
    assert prof_a_after["id"] == prof_a_before["id"]
    assert prof_a_after["username"] == new_a
    assert prof_a_after["role"] == "researcher"

    # 4. Verify User B isolation (never sees or mutates User A)
    _, prof_b_before = request_json("GET", "/profile", token=token_b)
    assert prof_b_before["id"] != prof_a_after["id"]
    assert prof_b_before["username"] == user_b

    new_b = f"bob_{suffix}"
    patch_b_status, prof_b_after = request_json("PATCH", "/profile", {"username": new_b}, token=token_b)
    assert patch_b_status == 200
    assert prof_b_after["id"] == prof_b_before["id"]
    assert prof_b_after["username"] == new_b

    # Confirm User A was completely untouched
    _, prof_a_check = request_json("GET", "/profile", token=token_a)
    assert prof_a_check["username"] == new_a

    print("ALL TWO-USER PROFILE SECURITY CHECKS PASSED!")
    print("User A:", prof_a_check)
    print("User B:", prof_b_after)
    print("Security diagnostic:", sec_body)


if __name__ == "__main__":
    main()