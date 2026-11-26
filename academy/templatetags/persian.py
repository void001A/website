from django import template

register = template.Library()
DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


@register.filter
def fa(value):
    return str(value).translate(DIGITS)


@register.filter
def toman(value):
    return 'رایگان' if int(value) == 0 else f'{int(value):,}'.replace(',', '٬').translate(DIGITS) + ' تومان'
