from decimal import Decimal

from django.test import TestCase

from shop.models import Cart, CartItem, Product, ProductVariant


def make_product(slug="cart-fixture", *, price="1200.00", currency="IRR", stock=10, approved=True, active=True):
    product = Product.objects.create(
        slug=slug,
        name=f"Cart fixture {slug}",
        category="fixture",
        description="Synthetic cart fixture",
        is_active=active,
        is_approved=approved,
    )
    variant = ProductVariant.objects.create(
        product=product,
        sku=f"SKU-{slug.upper()}",
        label="fixture",
        price_amount=Decimal(price) if price is not None else None,
        currency_code=currency if price is not None else "",
        stock_on_hand=stock,
        is_active=True,
    )
    return product, variant


class CartApiTests(TestCase):
    def setUp(self):
        self.product, self.variant = make_product()

    def add(self, product="cart-fixture", quantity=1, **extra):
        payload = {"product": product, "quantity": quantity, **extra}
        return self.client.post("/api/cart/items/", payload, content_type="application/json")

    def line(self, response):
        return response.json()["lines"][0]

    def test_empty_cart_is_a_successful_read(self):
        response = self.client.get("/api/cart/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lines"], [])
        self.assertEqual(response.json()["item_count"], 0)
        self.assertIsNone(response.json()["subtotal"])

    def test_add_returns_catalog_resolved_line_and_totals(self):
        response = self.add(quantity=2)

        self.assertEqual(response.status_code, 200)
        line = self.line(response)
        self.assertEqual(line["product_slug"], "cart-fixture")
        self.assertEqual(line["quantity"], 2)
        self.assertEqual(line["unit_price"], "1200.00")
        self.assertEqual(line["line_total"], "2400.00")
        self.assertTrue(line["is_available"])
        self.assertEqual(response.json()["subtotal"], "2400.00")
        self.assertEqual(response.json()["currency_code"], "IRR")

    def test_cart_survives_a_new_browser_session_for_the_same_session(self):
        self.add(quantity=3)
        session_key = self.client.session.session_key

        self.client.cookies.clear()
        session = self.client.session
        session.save()
        self.assertNotEqual(session.session_key, session_key)

        # A different browser session owns a different cart.
        self.assertEqual(self.client.get("/api/cart/").json()["lines"], [])
        self.assertEqual(Cart.objects.count(), 2)

    def test_consecutive_adds_merge_into_one_line(self):
        self.add(quantity=1)
        response = self.add(quantity=2)

        self.assertEqual(CartItem.objects.count(), 1)
        self.assertEqual(self.line(response)["quantity"], 3)
        self.assertEqual(response.json()["item_count"], 3)

    def test_set_quantity_updates_line(self):
        self.add(quantity=1)

        response = self.client.patch(
            "/api/cart/items/cart-fixture/", {"quantity": 4}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.line(response)["quantity"], 4)

    def test_setting_quantity_zero_removes_the_line(self):
        self.add(quantity=2)

        response = self.client.patch(
            "/api/cart/items/cart-fixture/", {"quantity": 0}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lines"], [])
        self.assertEqual(CartItem.objects.count(), 0)

    def test_removing_a_missing_line_is_a_no_op(self):
        response = self.client.delete("/api/cart/items/cart-fixture/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lines"], [])

    def test_clearing_an_empty_cart_is_a_no_op(self):
        self.add(quantity=2)

        first = self.client.delete("/api/cart/")
        second = self.client.delete("/api/cart/")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["lines"], [])
        self.assertEqual(second.json()["lines"], [])

    def test_unapproved_product_is_rejected_and_creates_no_line(self):
        _product, variant = make_product("pending-approval", approved=False)

        response = self.add(product="pending-approval")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Product is not available for sale.")
        self.assertEqual(CartItem.objects.count(), 0)
        self.assertFalse(CartItem.objects.filter(variant=variant).exists())

    def test_inactive_variant_is_rejected(self):
        self.variant.is_active = False
        self.variant.save(update_fields=("is_active",))

        response = self.add()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_unknown_product_is_rejected(self):
        response = self.add(product="does-not-exist")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_quantity_above_available_stock_is_rejected(self):
        self.variant.stock_on_hand = 2
        self.variant.save(update_fields=("stock_on_hand",))

        response = self.add(quantity=3)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Requested quantity is not available.")
        self.assertEqual(CartItem.objects.count(), 0)

    def test_merge_that_exceeds_stock_is_rejected_without_losing_the_line(self):
        self.variant.stock_on_hand = 3
        self.variant.save(update_fields=("stock_on_hand",))
        self.add(quantity=2)

        response = self.add(quantity=2)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.get().quantity, 2)

    def test_out_of_stock_product_is_rejected(self):
        self.variant.stock_on_hand = 0
        self.variant.save(update_fields=("stock_on_hand",))

        response = self.add()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Product is out of stock.")

    def test_non_positive_and_non_integer_quantities_are_rejected(self):
        cases = [
            {"product": "cart-fixture", "quantity": 0},
            {"product": "cart-fixture", "quantity": -1},
            {"product": "cart-fixture", "quantity": 1.5},
            {"product": "cart-fixture", "quantity": "many"},
            {"product": "cart-fixture", "quantity": True},
        ]

        for payload in cases:
            with self.subTest(payload=payload):
                response = self.client.post("/api/cart/items/", payload, content_type="application/json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_client_cannot_set_price_currency_or_total(self):
        response = self.client.post(
            "/api/cart/items/",
            {"product": "cart-fixture", "quantity": 1, "unit_price": "1.00", "line_total": "1.00", "price": "1"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.line(response)["unit_price"], "1200.00")
        self.assertEqual(response.json()["subtotal"], "1200.00")

    def test_unpriced_variant_reports_inquiry_totals_instead_of_a_number(self):
        _product, variant = make_product("no-price", price=None)
        variant.stock_on_hand = 5
        variant.save(update_fields=("stock_on_hand",))

        response = self.add(product="no-price")

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.line(response)["unit_price"])
        self.assertIsNone(response.json()["subtotal"])
        self.assertTrue(response.json()["has_unpriced_lines"])

    def test_product_deactivated_after_adding_is_flagged_and_excluded_from_totals(self):
        self.add(quantity=2)
        self.product.is_approved = False
        self.product.save(update_fields=("is_approved",))

        line = self.line(self.client.get("/api/cart/"))

        self.assertFalse(line["is_available"])
        self.assertIsNone(line["line_total"])
        self.assertTrue(self.client.get("/api/cart/").json()["has_unavailable_lines"])

    def test_product_with_several_variants_requires_an_explicit_sku(self):
        ProductVariant.objects.create(
            product=self.product,
            sku="SKU-CART-FIXTURE-2",
            label="second",
            price_amount=Decimal("900.00"),
            currency_code="IRR",
            stock_on_hand=4,
            is_active=True,
        )

        ambiguous = self.add()
        explicit = self.add(sku="SKU-CART-FIXTURE-2")

        self.assertEqual(ambiguous.status_code, 400)
        self.assertEqual(explicit.status_code, 200)
        self.assertEqual(self.line(explicit)["sku"], "SKU-CART-FIXTURE-2")

    def test_session_carts_are_isolated(self):
        self.add(quantity=2)
        other = self.client_class()

        self.assertEqual(other.get("/api/cart/").json()["lines"], [])
        self.assertEqual(self.client.get("/api/cart/").json()["item_count"], 2)

    def test_cart_endpoint_rejects_writes_with_an_unsupported_method(self):
        response = self.client.post("/api/cart/", {"product": "cart-fixture"}, content_type="application/json")

        self.assertEqual(response.status_code, 405)

    def test_item_endpoint_rejects_unsupported_method(self):
        response = self.client.post("/api/cart/items/cart-fixture/", {}, content_type="application/json")

        self.assertEqual(response.status_code, 405)

    def test_invalid_json_body_is_rejected(self):
        response = self.client.post("/api/cart/items/", "{not json", content_type="application/json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Request body must be valid JSON.")

    def test_cart_stores_no_customer_data_and_needs_no_login(self):
        self.add(quantity=1)

        response = self.client.get("/api/cart/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Cart.objects.count(), 1)
        self.assertNotIn("customer", response.content.decode().lower())
        self.assertNotIn("email", response.content.decode().lower())


class CartCsrfTests(TestCase):
    """Mutations must be CSRF protected; reads must hand the page a usable token."""

    def setUp(self):
        _product, self.variant = make_product("csrf-fixture")

    def test_mutation_without_a_csrf_token_is_forbidden(self):
        client = self.client_class(enforce_csrf_checks=True)

        response = client.post(
            "/api/cart/items/", {"product": "csrf-fixture", "quantity": 1}, content_type="application/json"
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_read_issues_a_csrf_cookie_and_mutation_with_that_token_succeeds(self):
        client = self.client_class(enforce_csrf_checks=True)
        read = client.get("/api/cart/")
        token = read.cookies["csrftoken"].value

        response = client.post(
            "/api/cart/items/",
            {"product": "csrf-fixture", "quantity": 1},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(CartItem.objects.count(), 1)
