from django.core.management.base import BaseCommand
from shop.models import Product, Category
from decimal import Decimal
import random

categories = [
    ("Supplements", "supplements"),
    ("Equipment", "equipment"),
    ("Apparel", "apparel"),
    ("Accessories", "accessories"),
]

cat_map = {}
for name, slug in categories:
    obj, _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})
    cat_map[slug] = obj


SAMPLES = [
    ("Whey Protein 2kg", "High-quality whey protein for muscle recovery."),
    ("Creatine Monohydrate", "Boost strength and performance with daily creatine."),
    ("Resistance Bands Set", "Full-body training bands with multiple resistance levels."),
    ("Adjustable Dumbbells", "Space-saving adjustable dumbbells for home workouts."),
    ("Yoga Mat Pro", "Non-slip mat for mobility and recovery sessions."),
    ("Shaker Bottle", "Leak-proof shaker for supplements and hydration."),
    ("Pre-Workout Booster", "Energy + focus blend for intense training."),
    ("Omega-3 Capsules", "Support joints and heart health with premium omega-3."),
    ("Gym Gloves", "Grip and protection for heavy lifts."),
    ("Compression T-Shirt", "Breathable compression for performance training."),
]


class Command(BaseCommand):
    help = "Seed demo products for homepage."

    def handle(self, *args, **options):
        created = 0

        for i in range(1, 21):
            name, desc = random.choice(SAMPLES)
            title = f"{name} #{i}"
            price = Decimal(random.randint(12, 220)) + Decimal(random.choice([0, 0.99, 0.49]))
            discount = random.choice([None, None, None, 10, 15, 20, 25, 30])
            rating = Decimal(str(round(random.uniform(3.4, 5.0), 2)))
            category = random.choice(list(cat_map.values()))

            obj, was_created = Product.objects.get_or_create(
                title=title,
                defaults={
                    "category": category,
                    "description": desc,
                    "price": price,
                    "discount_percent": discount,
                    "rating": rating,
                    "is_active": True,
                    "stock_quantity": random.randint(0, 50),

                },
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Seed complete. Created: {created} products."))
