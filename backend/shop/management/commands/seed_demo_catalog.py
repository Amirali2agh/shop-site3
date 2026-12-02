"""Development-only demo catalog so the cart can be exercised end to end.

The listings mirror the static demo page, which is exactly why `PRODUCT.md`
keeps them out of the production catalog: names, claims, and images come from a
brochure, no prices were supplied, and none of it is owner-approved. This
command therefore refuses to run outside DEBUG and never runs from a migration.
"""

import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from shop.models import Product, ProductVariant

DEMO_PRODUCTS = [
    ("keratin-gold", "کراتین نانو گلد مو", "keratin", "keratin-gold.webp", "محصول کراتین مو."),
    ("protein-repair", "پروتئین مو — احیا و صافی", "keratin", "protein-repair.webp", "پروتئین مو برای موهای خشک، وز و آسیب‌دیده."),
    ("botox", "بوتاکس مو", "keratin", "botox.webp", "بوتاکس مو برای مراقبت از مو."),
    ("protein-strong", "پروتئین مو — فرمول قوی", "keratin", "protein-strong.webp", "پروتئین مو برای موهای آسیب‌دیده."),
    ("argan-shampoo", "شامپو آرگان ترمیم‌کننده", "shampoo", "argan-shampoo.webp", "شامپوی آرگان برای مراقبت از مو."),
    ("daily-shampoo", "شامپو روزانه ۱&۲", "shampoo", "daily-shampoo.webp", "شامپوی روزانه برای پاک‌سازی و مراقبت."),
    ("care-shampoo", "شامپو کر (Care)", "shampoo", "care-shampoo.webp", "شامپوی مراقبتی مو."),
    ("collagen-mask", "ماسک داخل حمام کلاژن", "mask", "collagen-mask.webp", "ماسک کلاژن داخل حمام."),
    ("argan-mask", "ماسک آرگان", "mask", "argan-mask.webp", "ماسک آرگان داخل حمام."),
    ("silk-protein", "پروتئین ابریشم", "mask", "silk-protein.webp", "پروتئین ابریشم برای انواع مو."),
    ("argan-oil", "روغن آرگان", "oil", "argan-oil.webp", "روغن آرگان برای مراقبت و نرم‌کردن مو."),
    ("bleaching-powder", "پودر دکلره", "color", "bleaching-powder.webp", "پودر دکلره."),
    ("instant-dye", "رنگ موی Strong Instant", "color", "instant-dye-1.webp", "رنگ موی Strong Instant."),
    ("junior-supreme", "جونیور سوپریم", "keratin", "junior-supreme.webp", "محصول جونیور سوپریم."),
    ("moisture-hair-cream", "کرم مرطوب‌کنندهٔ مو", "mask", "hair-cream.webp", "کرم آبدار برای موهای خشک."),
    ("gentle-base-shampoo", "شامپوی پایهٔ ملایم", "shampoo", "basic-shampoo.webp", "شامپوی ساده برای مصرف روزانه."),
    ("castile-bar", "صابون کاستیل", "shampoo", "castile-soap.webp", "صابون گیاهی چندکاره."),
    ("warm-treatment-oil", "روغن گرم درمانی", "oil", "warm-oil.webp", "روغن برای ماساژ پوست سر."),
    ("rose-distillate", "گلاب مقطر", "mask", "distilled-rose.webp", "گلاب برای تازگی پوست سر."),
]

DEMO_STOCK = 25


class Command(BaseCommand):
    help = "Seed the unapproved demo catalog for local cart testing (DEBUG only)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--allow-non-debug",
            action="store_true",
            help="Run even when DJANGO_DEBUG is false. Never use this for a production catalog.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["allow_non_debug"]:
            raise CommandError(
                "Demo catalog seeding is a development-only step; it refuses to run with DJANGO_DEBUG=false. "
                "Real catalog data is an owner decision (issue #6)."
            )

        self.stderr.write(
            "WARNING: demo listings are brochure-derived and unapproved. "
            "They must never be told to customers as a real catalog."
        )

        created = updated = 0
        with transaction.atomic():
            for slug, name, category, image, description in DEMO_PRODUCTS:
                product, was_created = Product.objects.update_or_create(
                    slug=slug,
                    defaults={
                        "name": name,
                        "category": category,
                        "description": description,
                        "image_url": f"assets/products/{image}",
                        "is_active": True,
                        "is_approved": True,
                    },
                )
                created += int(was_created)
                updated += int(not was_created)
                ProductVariant.objects.update_or_create(
                    sku=f"DEMO-{slug.upper()}",
                    defaults={
                        "product": product,
                        "label": "دمو",
                        "price_amount": None,
                        "currency_code": "",
                        "stock_on_hand": DEMO_STOCK,
                        "is_active": True,
                    },
                )

        sys.stdout.write(f"Demo catalog ready: {created} created, {updated} updated, variants at {DEMO_STOCK} units.\n")
