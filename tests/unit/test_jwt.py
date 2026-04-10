from gateway.app.auth.jwt_handler import create_access_token, verify_token


class TestJWT:

    def test_create_and_verify(self):
        token = create_access_token("user123", "test@example.com")
        payload = verify_token(token)
        assert payload is not None
        assert payload.user_id == "user123"
        assert payload.email == "test@example.com"

    def test_invalid_token(self):
        payload = verify_token("invalid.token.here")
        assert payload is None

    def test_tampered_token(self):
        token = create_access_token("user1", "a@b.com")
        parts = token.split(".")
        tampered = parts[0] + "." + parts[1] + ".tamperedsignature"
        payload = verify_token(tampered)
        assert payload is None

    def test_empty_token(self):
        payload = verify_token("")
        assert payload is None
