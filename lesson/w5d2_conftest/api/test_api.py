def test_env_overridden(env):
    print(f"\n[api] env={env}")
    assert env == "api", "同名 fixture，最近的赢"


def test_parent_fixture_still_works(base_url):
    assert base_url == "http://demo.local", "没被覆盖的父级 fixture 照样能用"


def test_own_fixture(token, env):
    assert token == "token-for-api", "api/conftest 里的 token 依赖的是本层的 env"
