"""회원가 계산: 할인율을 읽는 곳과 금액을 계산하는 곳을 이 파일 한 곳에 둔다.

목록 · 상세 · 장바구니 · 주문 · 머리글 배너가 모두 여기를 부른다. 할인율의 값은 운영 설정이 정한다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(정수 퍼센트)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다: 할인율만큼 깎고 10원 미만은 버린다."""
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10


def unit_price(price, tier):
    """화면에 적용할 단가(원): 할인하는 등급은 회원가, 할인하지 않는 등급은 정가."""
    return member_price(price, tier) if discount_rate(tier) > 0 else price
