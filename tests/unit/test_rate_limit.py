from redis.exceptions import RedisError

from backend.core import rate_limit


class DummyClient:
    host = "127.0.0.1"


class DummyRequest:
    client = DummyClient()


def test_rate_limit_fail_open_on_redis_error(monkeypatch):
    def boom(*args, **kwargs):
        raise RedisError("down")

    monkeypatch.setattr(rate_limit.redis_client, "incr", boom)
    rate_limit.enforce_rate_limit(DummyRequest(), "test-scope")
