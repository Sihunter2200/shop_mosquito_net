from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models import Tariff  # Путь к твоей модели

async def seed_initial_tariffs(session: AsyncSession):
    initial_data = [
        Tariff(key="classic_m", name="Москитная сетка 'Крыло' (Классика)", price=2000),
        Tariff(key="anticat_m", name="Москитная сетка 'Крыло' (Антикошка)", price=3900),
        Tariff(key="antidust_m", name="Москитная сетка 'Крыло' (Антипыль)", price=5900),
        Tariff(key="light_b", name="Рулонная штора 'Альфа' (Светопропускающая)", price=1500),
        Tariff(key="blackout_b", name="Рулонная штора 'Альфа' (Блэкаут)", price=2300),
    ]

    fittings = [
        ("rb_f_white", "белая фурнитура"),
        ("rb_f_brown", "коричневая фурнитура"),
        ("rb_f_anthracite", "антрацитовая фурнитура"),
    ]
    fabrics = [
        ("rb_white_50", "Белый 50%", 1500),
        ("rb_beige_50", "Бежевый 50%", 1500),
        ("rb_brown_50", "Коричневый 50%", 1500),
        ("rb_white_blackout", "Белый блекаут", 2300),
        ("rb_beige_blackout", "Бежевый блекаут", 2300),
        ("rb_brown_blackout", "Коричневый блекаут", 2300),
    ]

    for fabric_key, fabric_name, price in fabrics:
        for fitting_key, fitting_name in fittings:
            initial_data.append(
                Tariff(
                    key=f"{fabric_key}_{fitting_key}",
                    name=f"Рулонная штора ({fabric_name}, {fitting_name})",
                    price=price,
                )
            )

    added_tariffs = []

    for tariff in initial_data:
        existing_tariff = await session.scalar(select(Tariff).where(Tariff.key == tariff.key))
        if existing_tariff is None:
            added_tariffs.append(tariff)

    if added_tariffs:
        print("[DB SEED] Добавляю отсутствующие базовые тарифы...")
        session.add_all(added_tariffs)
        await session.commit()
        print("[DB SEED] Базовые товары успешно добавлены!")
    else:
        print("[DB SEED] Тарифы уже есть в базе данных. Пропускаю.")
