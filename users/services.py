import stripe
from django.conf import settings
import requests

stripe.api_key = settings.STRIPE_SECRET_KEY


def convert_usd_to_rub(amount_usd):
    """Функция конвертации доллара в рубли с получением актуального курса через API"""

    try:
        response = requests.get('https://www.cbr-xml-daily.ru/latest.js', timeout=5)
        response.raise_for_status()

        data = response.json()
        usd_rate = data['rates']['USD']

        exchange_rate = 1 / usd_rate
        return amount_usd * exchange_rate

    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"Ошибка получения курса: {e}. Используется фиксированный курс 95 RUB/USD")
        fixed_rate = 95
        return amount_usd * fixed_rate


def create_stripe_product(name, description=None):
    """Функция создания продукта"""

    return stripe.Product.create(name=name, description=description)


def create_stripe_price(product_id, unit_amount, currency="rub"):
    """Функция создания цены"""

    return stripe.Price.create(product=product_id, unit_amount=unit_amount, currency=currency)


def create_checkout_session(price_id, success_url, cancel_url):
    """Функция создания сессии"""

    return stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="payment",
        success_url=success_url,
        cancel_url=cancel_url,
    )
