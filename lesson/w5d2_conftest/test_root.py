"""root 层的用例：env = root，base_url 可用。"""


def test_root_env(env, base_url):
    print(f"\n[root] env={env} base_url={base_url}")
    assert env == "root"
    assert base_url == "http://demo.local"
