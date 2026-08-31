from dataclasses import dataclass
import socket

from environs import Env

@dataclass
class Tg_bot:
    token: str
    superadmin: list[int]


@dataclass
class DbConfig:
    dsn: str
    is_echo: bool


@dataclass
class PaymentConfig:
    robokassa_merchant_login: str
    robokassa_password_1: str
    robokassa_password_2: str
    robokassa_is_test: bool
    robokassa_result_url: str
    robokassa_success_url: str
    robokassa_fail_url: str
    robokassa_payment_url: str
    currency: str


@dataclass
class WebConfig:
    host: str
    port: int


@dataclass
class SupportConfig:
    manager_chat_ids: list[int]
    manager_command_user_ids: list[int]
    admin_contact_id: int | None
    admin_contact_username: str


@dataclass
class NetworkConfig:
    proxy_url: str | None


@dataclass
class Config:
    tg_bot: Tg_bot
    db: DbConfig
    payment: PaymentConfig
    web: WebConfig
    support: SupportConfig
    network: NetworkConfig


def _int_list(values: list[str | int]) -> list[int]:
    result: list[int] = []
    for value in values:
        prepared_value = str(value).strip()
        if prepared_value:
            result.append(int(prepared_value))
    return result


def _optional_int(value: str) -> int | None:
    value = value.strip()
    return int(value) if value else None


def _db_host_for_runtime(host: str) -> str:
    if host != "postgres":
        return host

    try:
        socket.getaddrinfo(host, None)
    except socket.gaierror:
        return "localhost"

    return host


def load_config(path: str | None = None) -> Config:
    env = Env()
    env.read_env(path)

    manager_chat_ids = _int_list(env.list('MANAGER_CHAT_IDS', []))
    manager_command_user_ids = _int_list(
        env.list('MANAGER_COMMAND_USER_IDS', manager_chat_ids),
    )

    return Config(
        tg_bot=Tg_bot(
            token=env('BOT_TOKEN'),
            superadmin=[int(admin_id) for admin_id in env.list('ADMINS')],
        ),
        db=DbConfig(
            # asyncpg для асинхронной работы
            dsn=(
                f"postgresql+asyncpg://{env('DB_USER')}:{env('DB_PASSWORD')}"
                f"@{_db_host_for_runtime(env('DB_HOST'))}:{env('DB_PORT')}/{env('DB_NAME')}"
            ),
            is_echo=env.bool('DB_IS_ECHO'),
        ),
        payment=PaymentConfig(
            robokassa_merchant_login=env.str('ROBOKASSA_MERCHANT_LOGIN', ''),
            robokassa_password_1=env.str('ROBOKASSA_PASSWORD_1', ''),
            robokassa_password_2=env.str('ROBOKASSA_PASSWORD_2', ''),
            robokassa_is_test=env.bool('ROBOKASSA_IS_TEST', True),
            robokassa_result_url=env.str('ROBOKASSA_RESULT_URL', ''),
            robokassa_success_url=env.str('ROBOKASSA_SUCCESS_URL', ''),
            robokassa_fail_url=env.str('ROBOKASSA_FAIL_URL', ''),
            robokassa_payment_url=env.str(
                'ROBOKASSA_PAYMENT_URL',
                'https://auth.robokassa.ru/Merchant/Index.aspx',
            ),
            currency=env.str('PAYMENT_CURRENCY', 'RUB'),
        ),
        web=WebConfig(
            host=env.str('WEB_HOST', '0.0.0.0'),
            port=env.int('WEB_PORT', 8080),
        ),
        support=SupportConfig(
            manager_chat_ids=manager_chat_ids,
            manager_command_user_ids=manager_command_user_ids,
            admin_contact_id=_optional_int(env.str('ADMIN_CONTACT_ID', '')),
            admin_contact_username=env.str('ADMIN_CONTACT_USERNAME', ''),
        ),
        network=NetworkConfig(
            proxy_url=env.str('BOT_PROXY_URL', '') or None,
        ),
    )
