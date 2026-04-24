import asyncio
import sys
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.main.config import config
from src.questions.enums import CategoryType
from src.questions.models import Question, QuestionCategory
from src.user.enums import UserRole
from src.user.models import User

engine = create_async_engine(config.postgres.dsn_async)
async_session = async_sessionmaker(bind=engine, expire_on_commit=False)

CATEGORIES: list[dict] = [
    {"name": "Python", "category_type": CategoryType.TECHNICAL},
    {"name": "Databases", "category_type": CategoryType.TECHNICAL},
    {"name": "Web & API", "category_type": CategoryType.TECHNICAL},
    {"name": "DevOps & Infrastructure", "category_type": CategoryType.TECHNICAL},
    {"name": "Communication", "category_type": CategoryType.SOFT_SKILLS},
    {"name": "Teamwork", "category_type": CategoryType.SOFT_SKILLS},
    {"name": "Problem Solving", "category_type": CategoryType.SOFT_SKILLS},
]

QUESTIONS: dict[str, list[tuple[str, int]]] = {
    "Python": [
        ("Python'da list va tuple o'rtasidagi asosiy farq nima?", 1),
        ("*args va **kwargs nima va ularni qachon ishlatish kerak?", 1),
        ("Python'da GIL (Global Interpreter Lock) nima va u qanday ishlaydi?", 3),
        ("Decorator nima? Oddiy decorator yozing va tushuntiring.", 2),
        (
            "Python'da generator nima va u oddiy funksiyadan nimasi bilan farq qiladi?",
            2,
        ),
        ("Context manager nima? __enter__ va __exit__ metodlarini tushuntiring.", 3),
        (
            "Python'da memory management qanday ishlaydi? Garbage collector haqida gapiring.",
            4,
        ),
        ("asyncio kutubxonasi qanday ishlaydi? Event loop nima?", 3),
        ("Python'da metaclass nima va uni qachon ishlatish kerak?", 5),
        ("dataclass va Pydantic BaseModel o'rtasidagi farqlarni tushuntiring.", 3),
        ("Python'da type hinting qanday ishlaydi? Generic type nima?", 2),
        ("__slots__ nima va uni ishlatishning afzalliklari nimada?", 4),
        (
            "Python'da descriptor protocol nima? __get__, __set__, __delete__ ni tushuntiring.",
            5,
        ),
        ("map(), filter(), reduce() funksiyalarini misol bilan tushuntiring.", 1),
        ("Python'da exception handling best practices haqida gapiring.", 2),
    ],
    "Databases": [
        ("SQL'da JOIN turlari qanday? Har birini misol bilan tushuntiring.", 2),
        ("Index nima va u query performansiga qanday ta'sir qiladi?", 2),
        ("ACID printsiplari nima? Har birini tushuntiring.", 3),
        ("SQL va NoSQL ma'lumotlar bazalari o'rtasidagi farq nima?", 1),
        ("Database normalization nima? 1NF, 2NF, 3NF ni tushuntiring.", 3),
        ("PostgreSQL'da EXPLAIN ANALYZE nima va uni qanday ishlatish kerak?", 3),
        ("Database migration nima va nima uchun kerak?", 1),
        ("N+1 query muammosi nima va uni qanday hal qilish mumkin?", 3),
        ("Transaction isolation levels qanday? Har birini tushuntiring.", 4),
        ("PostgreSQL'da partitioning qanday ishlaydi va qachon kerak?", 5),
        ("Database connection pooling nima va nima uchun muhim?", 2),
        ("Optimistic va Pessimistic locking o'rtasidagi farq nima?", 4),
        ("SQL injection nima va undan qanday himoyalanish mumkin?", 2),
        ("Materialized view nima va oddiy view'dan farqi?", 4),
        (
            "Database replication turlari haqida gapiring. Master-slave vs multi-master.",
            5,
        ),
    ],
    "Web & API": [
        ("REST API nima? Asosiy printsiplarini sanab o'ting.", 1),
        (
            "HTTP status kodlarini guruhlarga bo'lib tushuntiring (2xx, 3xx, 4xx, 5xx).",
            1,
        ),
        ("Authentication va Authorization o'rtasidagi farq nima?", 2),
        ("JWT token qanday ishlaydi? Uning tarkibiy qismlarini tushuntiring.", 3),
        ("CORS nima va nima uchun kerak?", 2),
        ("REST va GraphQL o'rtasidagi farqlarni tushuntiring.", 3),
        ("WebSocket nima va oddiy HTTP dan qanday farq qiladi?", 3),
        ("API rate limiting nima va uni qanday implement qilish mumkin?", 3),
        (
            "OAuth 2.0 flow'larini tushuntiring. Authorization Code va Client Credentials farqi.",
            4,
        ),
        ("Microservices arxitekturasining afzalliklari va kamchiliklari.", 4),
        ("API versioning strategiyalari haqida gapiring.", 2),
        ("Idempotency nima va API dizaynida nima uchun muhim?", 3),
        ("HTTPS qanday ishlaydi? TLS handshake jarayonini tushuntiring.", 4),
        ("gRPC nima va REST bilan solishtirganda qachon yaxshiroq?", 5),
        ("Event-driven arxitektura nima? Message broker qanday ishlaydi?", 4),
    ],
    "DevOps & Infrastructure": [
        ("Docker nima va virtual mashinadan qanday farq qiladi?", 1),
        ("Docker Compose nima va qachon ishlatish kerak?", 2),
        ("CI/CD nima? Asosiy bosqichlarini tushuntiring.", 2),
        (
            "Environment variables nima uchun muhim va ularni qanday boshqarish kerak?",
            1,
        ),
        ("Nginx nima va uni reverse proxy sifatida qanday ishlatish mumkin?", 3),
        ("Redis nima va uni qanday holatlarda ishlatish kerak?", 2),
        ("Celery qanday ishlaydi? Worker, broker, backend nima?", 3),
        ("Docker image'ni optimallashtirish bo'yicha maslahatlar bering.", 4),
        (
            "Kubernetes asosiy tushunchalarini tushuntiring: Pod, Service, Deployment.",
            4,
        ),
        ("Monitoring va logging best practices haqida gapiring.", 3),
        ("Blue-green deployment va canary deployment farqi nima?", 4),
        (
            "Infrastructure as Code nima? Terraform yoki Ansible misol bilan tushuntiring.",
            5,
        ),
        ("Load balancing strategiyalari haqida gapiring.", 3),
        ("Horizontal va vertical scaling farqi nima? Qachon qaysi biri yaxshiroq?", 2),
        ("Container orchestration nima uchun kerak? Docker Swarm vs Kubernetes.", 5),
    ],
    "Communication": [
        ("Ish joyida samarali muloqot qilishning asosiy qoidalari nimalar?", 1),
        (
            "Jamoada fikr kelishmovchiligi yuzaga kelganda qanday munosabatda bo'lasiz?",
            2,
        ),
        ("Mijoz bilan qiyin suhbatni qanday olib borasiz? Misol keltiring.", 3),
        ("Texnik mavzuni texnik bo'lmagan kishiga qanday tushuntirasiz?", 2),
        ("Konstruktiv tanqid berish va qabul qilish haqida fikringiz.", 3),
        ("Ish jarayonida yozma va og'zaki muloqot qaysi hollarda samaraliroq?", 2),
        (
            "Masofaviy jamoada muloqot qilishning qiyinchiliklari va yechimlari nimalar?",
            3,
        ),
        ("Prezentatsiya tayyorlash va taqdimot qilish tajribangiz haqida gapiring.", 2),
        (
            "Bir nechta stakeholder'lar bilan ishlashda prioritetlarni qanday muvofiqlashtrasiz?",
            4,
        ),
        ("Madaniy farqlar bo'lgan jamoada qanday muloqot qilasiz?", 4),
    ],
    "Teamwork": [
        ("Ideal jamoa a'zosi qanday bo'lishi kerak deb o'ylaysiz?", 1),
        ("Jamoada konflikt yuzaga kelganida uni qanday hal qilasiz?", 2),
        ("Boshqa jamoa a'zosi o'z vazifasini bajarmayotganida nima qilasiz?", 3),
        ("Agile/Scrum metodologiyasida ishlash tajribangiz haqida gapiring.", 2),
        ("Yangi jamoa a'zosiga qanday yordam berasiz? Mentorlik tajribangiz bormi?", 3),
        ("Jamoa ichida bilim almashishni qanday tashkil qilgan bo'lar edingiz?", 3),
        (
            "Code review jarayoni haqida fikringiz. Uni qanday samarali qilish mumkin?",
            2,
        ),
        (
            "Bir vaqtda bir nechta loyihada ishlash tajribangiz bormi? Qanday boshqarasiz?",
            3,
        ),
        ("Rahbar bilan fikr kelishmovchiligi bo'lganda qanday yo'l tutasiz?", 4),
        (
            "Jamoadagi eng muvaffaqiyatli loyihangiz haqida gapiring. Sizning rolingiz nima edi?",
            2,
        ),
    ],
    "Problem Solving": [
        ("Murakkab texnik muammoga duch kelganingizda uni qanday hal qilasiz?", 2),
        ("Debugging jarayonida qanday yondashuvdan foydalanasiz?", 2),
        ("Vaqt bosimi ostida qaror qabul qilish haqida misol keltiring.", 3),
        (
            "Noma'lum texnologiya bilan ishlashga to'g'ri kelganmi? Qanday o'rgandingiz?",
            2,
        ),
        (
            "Loyihada kutilmagan muammo yuzaga kelganida birinchi qadamingiz nima bo'ladi?",
            1,
        ),
        (
            "Texnik qarz (technical debt) haqida fikringiz. Uni qanday boshqarish kerak?",
            3,
        ),
        ("Bir nechta yechim variantlari orasida qanday tanlaysiz?", 2),
        ("Production'da kritik xatolik yuzaga kelganida qanday harakat qilasiz?", 3),
        ("Katta va murakkab vazifani kichik qismlarga qanday bo'lasiz?", 2),
        ("O'z xatolaringizdan qanday saboq olasiz? Misol keltiring.", 3),
    ],
}


async def get_or_create_category(
    session: AsyncSession,
    name: str,
    category_type: CategoryType,
) -> UUID:
    stmt = select(QuestionCategory).where(QuestionCategory.name == name)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        return existing.id

    category = QuestionCategory(name=name, category_type=category_type)
    session.add(category)
    await session.flush()
    return category.id


async def get_admin_id(session: AsyncSession) -> UUID:
    stmt = select(User).where(User.role == UserRole.ADMIN).limit(1)
    result = await session.execute(stmt)
    admin = result.scalar_one_or_none()
    if not admin:
        print("ERROR: Admin user not found. Create one first.")
        sys.exit(1)
    return admin.id


async def seed() -> None:
    async with async_session() as session:
        admin_id = await get_admin_id(session)

        category_ids: dict[str, UUID] = {}
        for cat in CATEGORIES:
            cat_id = await get_or_create_category(
                session, cat["name"], cat["category_type"]
            )
            category_ids[cat["name"]] = cat_id

        count = 0
        for cat_name, questions in QUESTIONS.items():
            for text, difficulty in questions:
                existing = await session.execute(
                    select(Question).where(Question.text == text).limit(1)
                )
                if existing.scalar_one_or_none():
                    continue

                session.add(
                    Question(
                        text=text,
                        category_id=category_ids[cat_name],
                        difficulty=difficulty,
                        created_by_id=admin_id,
                    )
                )
                count += 1

        await session.commit()
        print(f"Seeded {count} new questions across {len(CATEGORIES)} categories.")


if __name__ == "__main__":
    asyncio.run(seed())
