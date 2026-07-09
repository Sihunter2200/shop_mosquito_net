from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from hashlib import md5
from urllib.parse import urlencode


ROBOKASSA_PAYMENT_URL = "https://auth.robokassa.ru/Merchant/Index.aspx"


def format_out_sum(out_sum: int | float | Decimal | str) -> str:
    amount = Decimal(str(out_sum)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{amount:.2f}"


def _signature(parts: list[str]) -> str:
    source = ":".join(parts)
    return md5(source.encode("utf-8")).hexdigest().upper()


def _sorted_shp_parts(values: dict[str, str]) -> list[str]:
    return [
        f"{key}={values[key]}"
        for key in sorted(values)
        if key.lower().startswith("shp_")
    ]


def create_payment_signature(
    *,
    merchant_login: str,
    out_sum: str,
    inv_id: int,
    password_1: str,
    shp_params: dict[str, str] | None = None,
) -> str:
    parts = [merchant_login, out_sum, str(inv_id), password_1]
    if shp_params:
        parts.extend(_sorted_shp_parts(shp_params))
    return _signature(parts)


def create_result_signature(
    *,
    out_sum: str,
    inv_id: int,
    password_2: str,
    shp_params: dict[str, str] | None = None,
) -> str:
    parts = [out_sum, str(inv_id), password_2]
    if shp_params:
        parts.extend(_sorted_shp_parts(shp_params))
    return _signature(parts)


def build_payment_url(
    *,
    merchant_login: str,
    password_1: str,
    out_sum: int | float | Decimal | str,
    inv_id: int,
    description: str,
    is_test: bool,
    payment_url: str = ROBOKASSA_PAYMENT_URL,
    culture: str = "ru",
    encoding: str = "utf-8",
) -> str:
    formatted_sum = format_out_sum(out_sum)
    signature_value = create_payment_signature(
        merchant_login=merchant_login,
        out_sum=formatted_sum,
        inv_id=inv_id,
        password_1=password_1,
    )
    params: dict[str, str | int] = {
        "MerchantLogin": merchant_login,
        "OutSum": formatted_sum,
        "InvId": inv_id,
        "Description": description[:100],
        "SignatureValue": signature_value,
        "Culture": culture,
        "Encoding": encoding,
    }
    if is_test:
        params["IsTest"] = 1
    return f"{payment_url}?{urlencode(params)}"


def verify_result_signature(
    *,
    out_sum: str,
    inv_id: int,
    received_signature: str,
    password_2: str,
    shp_params: dict[str, str] | None = None,
) -> bool:
    expected_signature = create_result_signature(
        out_sum=out_sum,
        inv_id=inv_id,
        password_2=password_2,
        shp_params=shp_params,
    )
    return expected_signature.lower() == received_signature.lower()
