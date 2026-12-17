"""상품 목록 표의 회원가 칸에 쓰는 템플릿 필터.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template

from catalog import pricing

register = template.Library()


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 목록에 보일 회원가(원)를 계산한다."""
    return pricing.member_price(price, tier)


@register.simple_tag
def member_discount_rate(tier):
    """머리글 배너에 적을 회원 등급의 할인율(정수 퍼센트)."""
    return pricing.discount_rate(tier)
