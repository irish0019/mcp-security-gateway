from security import MCPRateLimiter, sanitize_input


def test_sanitize_input_neutralizes_drop_table_attempt():
    malicious_input = "SELECT * FROM users; DROP TABLE users;--"

    sanitized = sanitize_input(malicious_input)

    assert "DROP TABLE" not in sanitized.upper()
    assert ";" not in sanitized
    assert "--" not in sanitized


def test_rate_limiter_allows_five_requests_and_blocks_sixth():
    limiter = MCPRateLimiter("test-client")

    allowed_results = [limiter.allow_request() for _ in range(5)]
    sixth_request_allowed = limiter.allow_request()

    assert allowed_results == [True, True, True, True, True]
    assert sixth_request_allowed is False