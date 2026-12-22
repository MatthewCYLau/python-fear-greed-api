from unittest.mock import Mock

from api.analysis import views as analysis_views


PUBSUB_PUSH_AUDIENCE = "https://example.run.app"
PUBSUB_PUSH_URL = "/api/subscription-push"
PUBSUB_PUSH_SERVICE_ACCOUNT = (
    "python-api-pubsub-invoker@open-source-apps-001.iam.gserviceaccount.com"
)


def test_subscription_push_rejects_missing_bearer_token(test_client, monkeypatch):
    monkeypatch.setenv("PUBSUB_PUSH_AUDIENCE", PUBSUB_PUSH_AUDIENCE)

    response = test_client.post(PUBSUB_PUSH_URL, json={})

    assert response.status_code == 401


def test_subscription_push_rejects_invalid_oidc_token(
    test_client, monkeypatch
):
    monkeypatch.setenv("PUBSUB_PUSH_AUDIENCE", PUBSUB_PUSH_AUDIENCE)
    verify_token = Mock(side_effect=ValueError("Invalid token"))
    monkeypatch.setattr(analysis_views.id_token, "verify_oauth2_token", verify_token)

    response = test_client.post(
        PUBSUB_PUSH_URL, headers={"Authorization": "Bearer invalid"}, json={}
    )

    assert response.status_code == 401
    verify_token.assert_called_once()


def test_subscription_push_rejects_different_service_account(
    test_client, monkeypatch
):
    monkeypatch.setenv("PUBSUB_PUSH_AUDIENCE", PUBSUB_PUSH_AUDIENCE)
    monkeypatch.setattr(
        analysis_views.id_token,
        "verify_oauth2_token",
        Mock(return_value={"email": "other@example.com", "email_verified": True}),
    )

    response = test_client.post(
        PUBSUB_PUSH_URL, headers={"Authorization": "Bearer valid"}, json={}
    )

    assert response.status_code == 403


def test_subscription_push_verifies_expected_identity_and_audience(
    test_client, monkeypatch
):
    monkeypatch.setenv("PUBSUB_PUSH_AUDIENCE", PUBSUB_PUSH_AUDIENCE)
    verify_token = Mock(
        return_value={
            "email": PUBSUB_PUSH_SERVICE_ACCOUNT,
            "email_verified": True,
        }
    )
    monkeypatch.setattr(analysis_views.id_token, "verify_oauth2_token", verify_token)

    response = test_client.post(
        PUBSUB_PUSH_URL, headers={"Authorization": "Bearer valid"}, json={}
    )

    assert response.status_code == 400
    verify_token.assert_called_once()
    assert verify_token.call_args.args[0] == "valid"
    assert verify_token.call_args.args[2] == PUBSUB_PUSH_AUDIENCE


def test_subscription_push_fails_if_audience_is_not_configured(
    test_client, monkeypatch
):
    monkeypatch.delenv("PUBSUB_PUSH_AUDIENCE", raising=False)

    response = test_client.post(
        PUBSUB_PUSH_URL, headers={"Authorization": "Bearer valid"}, json={}
    )

    assert response.status_code == 500
