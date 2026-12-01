from tests.helpers import create_test_user, log_in, add_records

def test_csv_neutralises_cells(client, app):
    user_id = create_test_user(app.config["DATABASE"])
    log_in(client, user_id)

    descriptions = [
    "=HYPERLINK('https://malicious-site.com', 'Click Here')",
    "+123456",
    "-123456",
    "@SUM(A1:A10)"
    ]

    add_records(app.config["DATABASE"], descriptions[0], client, user_id)
    add_records(app.config["DATABASE"], descriptions[1], client, user_id)
    add_records(app.config["DATABASE"], descriptions[2], client, user_id)
    add_records(app.config["DATABASE"], descriptions[3], client, user_id)

    response = client.get("/records/export?year=2026")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"

    csv_content = response.data.decode("utf-8")

    expected = [
    "'=HYPERLINK('https://malicious-site.com', 'Click Here')",
    "'+123456",
    "'-123456",
    "'@SUM(A1:A10)"
    ]

    assert expected[0] in csv_content
    assert expected[1] in csv_content
    assert expected[2] in csv_content
    assert expected[3] in csv_content

def test_post_without_csrf_token(client, app):

    response = client.post(
        "/login",
        data={
            "username": "eugene",
            "password": "Difficult123Password!"
        }
    )

    assert response.status_code == 400
    
    
def test_login_throttle_ignores_spoofed_x_real_ip(client, app):
    """Changing the X-Real-IP header must not reset the failed-login counter."""
    create_test_user(app.config["DATABASE"])

    with client.session_transaction() as session:
        session["csrf_token"] = "test-token"

    statuses = []
    for attempt in range(7):
        response = client.post(
            "/login",
            data={
                "username": "eugene",
                "password": f"WrongPassword{attempt}",
                "csrf_token": "test-token",
            },
            headers={"X-Real-IP": f"10.0.0.{attempt}"},
        )
        statuses.append(response.status_code)

    assert statuses[:5] == [200] * 5
    assert statuses[5:] == [429, 429]