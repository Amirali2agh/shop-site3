from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import connections
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature

from shop.cart import add_item, clear, remove_item, serialize_cart, set_quantity
from shop.models import Cart, CartItem, Product, ProductVariant


def make_variant(slug="service-fixture", *, stock=10, price="500.00", active=True, approved=True):
    product = Product.objects.create(
        slug=slug,
        name=f"Service fixture {slug}",
        is_active=active,
        is_approved=approved,
    )
    return ProductVariant.objects.create(
        product=product,
        sku=f"SERVICE-{slug.upper()}",
        price_amount=Decimal(price) if price is not None else None,
        currency_code="IRR" if price is not None else "",
        stock_on_hand=stock,
        is_active=active,
    )


class CartServiceTests(TestCase):
    def setUp(self):
        self.variant = make_variant()
        self.session_key = "service-session-key"

    def test_adding_merges_by_variant_and_tracks_item_counts(self):
        add_item(session_key=self.session_key, product_slug="service-fixture", quantity=1)
        cart = add_item(session_key=self.session_key, product_slug="service-fixture", quantity=2)

        snapshot = serialize_cart(cart)

        self.assertEqual(snapshot["line_count"], 1)
        self.assertEqual(snapshot["item_count"], 3)
        self.assertEqual(CartItem.objects.count(), 1)

    def test_one_session_cart_is_reused_across_calls(self):
        add_item(session_key=self.session_key, product_slug="service-fixture")
        add_item(session_key=self.session_key, sku="SERVICE-SERVICE-FIXTURE", quantity=1)

        self.assertEqual(Cart.objects.count(), 1)
        self.assertEqual(CartItem.objects.get().quantity, 2)

    def test_setting_a_quantity_requires_an_existing_line(self):
        with self.assertRaisesMessage(ValidationError, "This product is not in the cart."):
            set_quantity(session_key=self.session_key, product_slug="service-fixture", quantity=2)

    def test_setting_a_quantity_beyond_stock_is_rejected(self):
        add_item(session_key=self.session_key, product_slug="service-fixture", quantity=1)

        with self.assertRaisesMessage(ValidationError, "Requested quantity is not available."):
            set_quantity(session_key=self.session_key, product_slug="service-fixture", quantity=11)

        self.assertEqual(CartItem.objects.get().quantity, 1)

    def test_removing_and_clearing_are_idempotent(self):
        add_item(session_key=self.session_key, product_slug="service-fixture", quantity=2)

        remove_item(session_key=self.session_key, product_slug="service-fixture")
        remove_item(session_key=self.session_key, product_slug="service-fixture")
        clear(session_key=self.session_key)
        clear(session_key=self.session_key)

        self.assertEqual(CartItem.objects.count(), 0)

    def test_quantity_limits_reject_absurd_values(self):
        with self.assertRaises(ValidationError):
            add_item(session_key=self.session_key, product_slug="service-fixture", quantity=100_001)

    def test_a_cart_requires_a_session(self):
        with self.assertRaises(ValidationError):
            add_item(session_key="", product_slug="service-fixture")


@skipUnlessDBFeature("has_select_for_update")
class ConcurrentCartTests(TransactionTestCase):
    """The last unit in stock must not be added twice by parallel requests."""

    reset_sequences = True

    def test_two_concurrent_adds_cannot_oversell_the_last_unit(self):
        make_variant("race-fixture", stock=1)
        gate = Barrier(2)

        def add_one():
            from django.db import close_old_connections

            close_old_connections()
            try:
                gate.wait(timeout=10)
                try:
                    add_item(session_key="race-session", product_slug="race-fixture", quantity=1)
                    return "accepted"
                except ValidationError:
                    return "rejected"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _index: add_one(), range(2)))

        self.assertCountEqual(outcomes, ["accepted", "rejected"])
        self.assertEqual(CartItem.objects.get().quantity, 1)
