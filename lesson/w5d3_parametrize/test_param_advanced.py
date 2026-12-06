"""test_param_advanced.py —— Day3 进阶：笛卡尔积 / indirect / 参数化 fixture / 数据驱动

四个"项目1 一定会用到"的写法：
    ① 两个 parametrize 叠加 = 笛卡尔积（组合覆盖）
    ② indirect=True：参数不直接给用例，而是先喂给 fixture（造数据）
    ③ @pytest.fixture(params=[...])：fixture 自己带参数，用例自动跑 N 遍
    ④ 参数从外部文件读（cases.json）→ 数据驱动雏形，W6 会升级成 YAML/Excel
"""

import json
from pathlib import Path

import pytest

from biz import discount, is_valid_phone

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))


# ══════════════════════════════════════════════════════
# ① 笛卡尔积：两个装饰器叠加，用例数 = 3 × 2 = 6
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize("price", [100, 199, 88.8])
@pytest.mark.parametrize("rate", [0.8, 0.5])
def test_cross_product(price, rate):
    result = discount(price, rate)
    assert 0 <= result <= price


# ══════════════════════════════════════════════════════
# ② indirect：参数先喂给 fixture，用例拿到的是 fixture 的返回值
# ══════════════════════════════════════════════════════
@pytest.fixture
def order(request):
    """把参数当作"要造哪种订单"的指令：request.param 就是 parametrize 传进来的值。"""
    sku = request.param
    return {"id": f"ORD-{sku}", "sku": sku, "status": "created"}


@pytest.mark.parametrize("order", ["A1", "B2"], indirect=True)
def test_order_created(order):
    assert order["sku"] in ("A1", "B2")
    assert order["status"] == "created"


# ══════════════════════════════════════════════════════
# ③ 参数化 fixture：fixture 自带 params，用到它的用例自动跑 N 遍
# ══════════════════════════════════════════════════════
@pytest.fixture(params=["13812345678", "15912345678", "19912345678"])
def phone(request):
    return request.param


def test_phone_from_parametrized_fixture(phone):
    """3 个号码 → 这条用例自动展开成 3 条独立用例（fixture 带 params）。"""
    assert is_valid_phone(phone), f"这个号码不合法：{phone}"


# ══════════════════════════════════════════════════════
# ④ 数据驱动：参数从 cases.json 读（用例代码里没有数据）
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize("case", CASES["phone_cases"], ids=[c["name"] for c in CASES["phone_cases"]])
def test_phone_data_driven(case):
    assert is_valid_phone(case["value"]) is case["expected"], f"用例：{case['name']}"
