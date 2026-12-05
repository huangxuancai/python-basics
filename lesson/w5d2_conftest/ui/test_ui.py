def test_env_inherited(env):
    print(f"\n[ui] env={env}")
    assert env == "root", "本层没定义 env，继承父级"


def test_own_driver(driver):
    assert driver == "fake-browser"


# 兄弟目录互不可见：api/ 里定义的 token，在 ui/ 里请求会报
#   E fixture 'token' not found
# 想验证就把下面这段的注释放开（会红）：
#
# def test_api_fixture_not_visible(token):
#     assert token
