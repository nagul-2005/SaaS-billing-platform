import random
from datetime import datetime, timedelta, timezone
from database import engine, SessionLocal, Base
from models import User, Plan, Subscription, UsageLog

def seed_database():
    print("Creating database tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("Seeding Plans...")
        plans = [
            Plan(
                name="Basic",
                base_price_cents=1000,       # $10.00
                monthly_quota=500,          # 500 units
                overage_rate_cents=5        # $0.05 / unit overage
            ),
            Plan(
                name="Pro",
                base_price_cents=3000,       # $30.00
                monthly_quota=2500,         # 2,500 units
                overage_rate_cents=3        # $0.03 / unit overage
            ),
            Plan(
                name="Enterprise",
                base_price_cents=10000,      # $100.00
                monthly_quota=10000,        # 10,000 units
                overage_rate_cents=1        # $0.01 / unit overage
            )
        ]
        db.add_all(plans)
        db.commit()

        # Refresh plans to get IDs
        for p in plans:
            db.refresh(p)
        basic_plan, pro_plan, ent_plan = plans[0], plans[1], plans[2]

        print("Seeding Users...")
        users = [
            User(email="alice@example.com", status="active"),      # Heavy Pro user
            User(email="bob@example.com", status="active"),        # Basic user (light overage)
            User(email="charlie@example.com", status="suspended"),  # Suspended user
            User(email="diana@example.com", status="active"),      # Enterprise user
            User(email="eve@example.com", status="active"),        # Pro user (canceled sub)
        ]
        db.add_all(users)
        db.commit()

        for u in users:
            db.refresh(u)

        print("Seeding Subscriptions...")
        now = datetime.now(timezone.utc)
        start_of_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        thirty_days_ago = now - timedelta(days=30)

        subscriptions = [
            Subscription(user_id=users[0].id, plan_id=pro_plan.id, start_date=thirty_days_ago, status="active"),
            Subscription(user_id=users[1].id, plan_id=basic_plan.id, start_date=thirty_days_ago, status="active"),
            Subscription(user_id=users[2].id, plan_id=basic_plan.id, start_date=thirty_days_ago, status="active"),
            Subscription(user_id=users[3].id, plan_id=ent_plan.id, start_date=thirty_days_ago, status="active"),
            Subscription(user_id=users[4].id, plan_id=pro_plan.id, start_date=thirty_days_ago, status="canceled"),
        ]
        db.add_all(subscriptions)
        db.commit()

        for s in subscriptions:
            db.refresh(s)

        print("Seeding ~2,500 Usage Logs across the last 30 days...")
        usage_logs = []
        # Target active subscriptions (indices 0, 1, 2, 3, 4)
        # Alice (Pro): heavy usage ~ 3200 units total (overage)
        # Bob (Basic): moderate usage ~ 750 units total (overage)
        # Charlie (Suspended): ~ 200 units past usage
        # Diana (Enterprise): ~ 8000 units (under quota)
        # Eve (Canceled sub): ~ 400 units past usage

        sub_weight_map = {
            subscriptions[0].id: (3200, 700),  # Alice: ~700 logs, total ~3200 units
            subscriptions[1].id: (750, 500),   # Bob: ~500 logs, total ~750 units
            subscriptions[2].id: (200, 200),   # Charlie: ~200 logs
            subscriptions[3].id: (8000, 900),  # Diana: ~900 logs, total ~8000 units
            subscriptions[4].id: (400, 200),   # Eve: ~200 logs
        }

        for sub_id, (target_units, num_logs) in sub_weight_map.items():
            base_units_per_log = target_units // num_logs
            for _ in range(num_logs):
                # Random timestamp within last 30 days
                seconds_offset = random.randint(0, 30 * 24 * 3600)
                log_time = now - timedelta(seconds=seconds_offset)
                
                # Introduce slight variance in units
                units = max(1, base_units_per_log + random.randint(-2, 3))
                usage_logs.append(
                    UsageLog(
                        subscription_id=sub_id,
                        timestamp=log_time,
                        units_consumed=units
                    )
                )

        db.add_all(usage_logs)
        db.commit()
        print(f"Successfully seeded {len(usage_logs)} usage logs!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
