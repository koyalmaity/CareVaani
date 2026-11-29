"""Tests for family care circle invitations and strict backend consent enforcement."""

from tests.helpers import register_user


def test_family_permissions_enforced_by_backend(client):
    elder = register_user(client, "elder@example.com", "Dadi Maa", role="elder")
    family = register_user(client, "son@example.com", "Vikram", role="family")
    outsider = register_user(client, "stranger@example.com", "Stranger", role="family")

    elder_headers = {"Authorization": f"Bearer {elder['access_token']}"}
    family_headers = {"Authorization": f"Bearer {family['access_token']}"}
    outsider_headers = {"Authorization": f"Bearer {outsider['access_token']}"}
    elder_id = elder["user"]["id"]

    # Add a medicine & task for elder
    client.post(
        "/api/medicines",
        json={"name": "Thyronorm", "dosage": "50 mcg", "schedules": [{"time_of_day": "07:00"}]},
        headers=elder_headers,
    )
    client.post("/api/tasks", json={"title": "Morning prayer"}, headers=elder_headers)

    # Elder invites family member
    invite = client.post(
        "/api/family/invite",
        json={"name": "Vikram", "invited_email": "son@example.com", "relationship_label": "Son"},
        headers=elder_headers,
    )
    assert invite.status_code == 201
    member_id = invite.json()["id"]
    invite_code = invite.json()["invite_code"]

    # Outsider cannot view elder dashboard
    denied = client.get(f"/api/family/dashboard/{elder_id}", headers=outsider_headers)
    assert denied.status_code == 403

    # Family member joins using invite code
    join = client.post(
        "/api/family/join",
        json={"invite_code": invite_code},
        headers=family_headers,
    )
    assert join.status_code == 200

    # Family views dashboard with default permissions
    dash1 = client.get(f"/api/family/dashboard/{elder_id}", headers=family_headers)
    assert dash1.status_code == 200
    assert dash1.json()["medicine_adherence"] is not None
    assert dash1.json()["pending_tasks"] is not None
    assert dash1.json()["recent_activity"] is None  # False by default

    # Elder disables medicine sharing
    perm_upd = client.put(
        f"/api/family/permissions/{member_id}",
        json={"can_view_medicines": False},
        headers=elder_headers,
    )
    assert perm_upd.status_code == 200

    dash2 = client.get(f"/api/family/dashboard/{elder_id}", headers=family_headers)
    assert dash2.status_code == 200
    assert dash2.json()["medicine_adherence"] is None

    # Elder revokes overall consent -> 403 Forbidden
    client.put(
        f"/api/family/permissions/{member_id}",
        json={"consent_given": False},
        headers=elder_headers,
    )
    dash3 = client.get(f"/api/family/dashboard/{elder_id}", headers=family_headers)
    assert dash3.status_code == 403

