from datetime import timedelta

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from cart.models import Cart, CartItem
from catalog.models import Category, Product
from management.forms import ProductForm
from order.forms import OrderStatusForm
from order.models import Order, OrderItem


class OrderStockConfirmationTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username='stock-admin',
            email='stock-admin@example.com',
            password='test-password',
        )
        self.customer = get_user_model().objects.create_user(
            username='order-customer',
            email='customer@example.com',
            password='test-password',
        )
        self.other_customer = get_user_model().objects.create_user(
            username='other-customer',
            email='other@example.com',
            password='test-password',
        )
        self.category = Category.objects.create(name='Stock test')
        self.product = Product.objects.create(
            category=self.category,
            image='products/test.jpg',
            name='Produit de test',
            description='Produit pour tester la confirmation de commande.',
            price='10.00',
            quantity=33,
            is_available=True,
        )
        self.order = Order.objects.create(
            user=self.customer,
            first_name='Test',
            last_name='Stock',
            email='test@example.com',
            phone='000000000',
            address='Adresse de test',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.PENDING,
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=3,
        )
        self.client.force_login(self.admin)

    def test_valid_bound_status_form_updates_instance_before_save(self):
        form = OrderStatusForm(
            {'status': Order.Status.CONFIRMED},
            instance=self.order,
        )

        self.assertEqual(self.order.status, Order.Status.PENDING)
        self.assertTrue(form.is_valid())
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)

    def test_confirming_pending_order_decrements_stock(self):
        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CONFIRMED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response['Location'],
            reverse(
                'management:management_order_detail',
                args=[self.order.pk],
            ),
        )
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)

    def test_confirmation_with_insufficient_stock_does_not_change_stock(self):
        self.product.quantity = 2
        self.product.save(update_fields=['quantity'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CONFIRMED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(
            response.status_code,
            200,
            f"La vue a redirigé vers {response.get('Location')!r}.",
        )
        self.assertEqual(self.product.quantity, 2)
        self.assertEqual(self.order.status, Order.Status.PENDING)
        self.assertFalse(self.order.stock_deducted)
        self.assertContains(response, 'ne suffit plus')

    def test_cancelling_confirmed_order_restores_stock(self):
        self.order.status = Order.Status.CONFIRMED
        self.order.stock_deducted = True
        self.order.save(update_fields=['status', 'stock_deducted'])
        self.product.quantity = 30
        self.product.save(update_fields=['quantity'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CANCELLED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        self.assertEqual(self.product.quantity, 33)
        self.assertFalse(self.order.stock_deducted)

    def test_staff_can_view_order_owned_by_a_customer(self):
        response = self.client.get(
            reverse(
                'management:management_order_detail',
                args=[self.order.pk],
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['order'], self.order)

    def test_customer_cannot_view_another_customers_order(self):
        self.client.force_login(self.other_customer)

        response = self.client.get(
            reverse('order:order_detail', args=[self.order.pk]),
        )

        self.assertEqual(response.status_code, 404)

    def test_management_order_list_filters_all_customers_by_status(self):
        confirmed_order = Order.objects.create(
            user=self.other_customer,
            first_name='Autre',
            last_name='Client',
            email='other@example.com',
            phone='000000001',
            address='Adresse de test',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.CONFIRMED,
        )

        response = self.client.get(
            reverse('management:management_order_list'),
            {'status': Order.Status.CONFIRMED},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['orders']), [confirmed_order])

    def test_management_product_table_keeps_header_outside_search_results(self):
        response = self.client.get(
            reverse('management:management_product_list'),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<th>Product name</th>')
        self.assertContains(response, '<th>Archivé</th>')
        self.assertContains(response, 'name="is_archived"')
        self.assertContains(response, '<tbody data-search-results>')

    def test_logout_confirmation_is_available_on_management_and_shop_pages(self):
        management_response = self.client.get(
            reverse('management:management_product_list'),
        )
        shop_response = self.client.get(reverse('catalog:home'))

        self.assertContains(management_response, 'data-logout-confirm')
        self.assertContains(management_response, 'data-logout-dialog')
        self.assertContains(management_response, 'method="post"')
        self.assertContains(shop_response, 'data-logout-confirm')
        self.assertContains(shop_response, 'data-logout-dialog')

    def test_logout_confirmation_post_logs_user_out(self):
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('catalog:home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_product_form_includes_archive_field_and_archiving_disables_availability(self):
        form = ProductForm(
            data={
                'category': self.category.pk,
                'name': self.product.name,
                'description': self.product.description,
                'price': self.product.price,
                'quantity': self.product.quantity,
                'is_available': 'on',
                'is_archived': 'on',
            },
            instance=self.product,
        )

        self.assertIn('is_archived', form.fields)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertTrue(form.cleaned_data['is_archived'])
        self.assertFalse(form.cleaned_data['is_available'])

    def test_add_product_page_renders_archive_field(self):
        response = self.client.get(reverse('management:add_product'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="is_archived"')
        self.assertContains(response, 'Archiver le produit')

    def test_editing_product_to_archived_removes_it_from_carts(self):
        cart = Cart.objects.create(user=self.customer)
        cart_item = CartItem.objects.create(
            cart=cart,
            product=self.product,
            quantity=1,
        )

        response = self.client.post(
            reverse('management:modify_product', args=[self.product.slug]),
            {
                'category': self.category.pk,
                'name': self.product.name,
                'description': self.product.description,
                'price': self.product.price,
                'quantity': self.product.quantity,
                'is_available': 'on',
                'is_archived': 'on',
            },
        )

        self.product.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.product.is_archived)
        self.assertFalse(self.product.is_available)
        self.assertFalse(CartItem.objects.filter(pk=cart_item.pk).exists())

    def test_delete_confirmation_indicates_archiving_for_ordered_product(self):
        response = self.client.get(
            reverse('management:management_product_list'),
        )

        self.assertContains(response, 'data-has-orders="true"')

    def test_delete_confirmation_indicates_permanent_deletion_without_orders(self):
        product = Product.objects.create(
            category=self.category,
            image='products/unused.jpg',
            name='Produit jamais commandé',
            description='Aucune commande ne référence ce produit.',
            price='5.00',
            quantity=5,
            is_available=True,
        )

        response = self.client.get(
            reverse('management:management_product_list'),
        )

        self.assertContains(response, f'data-slug="{product.slug}"')
        self.assertContains(response, 'data-has-orders="false"')

    def test_category_can_be_deleted_by_superuser(self):
        category = Category.objects.create(name='Catégorie à supprimer')

        response = self.client.post(
            reverse('management:del_category'),
            {'slug': category.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_category_with_products_cannot_be_deleted(self):
        response = self.client.post(
            reverse('management:del_category'),
            {'slug': self.category.slug},
        )

        self.assertEqual(response.status_code, 409)
        self.assertFalse(response.json()['success'])
        self.assertIn('produits sont encore associés', response.json()['notification'])
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())

    def test_ordered_product_is_archived_and_removed_from_carts(self):
        cart = Cart.objects.create(user=self.customer)
        cart_item = CartItem.objects.create(
            cart=cart,
            product=self.product,
            quantity=1,
        )

        response = self.client.post(
            reverse('management:del_product'),
            {'slug': self.product.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertTrue(response.json()['archived'])
        self.product.refresh_from_db()
        self.assertTrue(self.product.is_archived)
        self.assertFalse(self.product.is_available)
        self.assertTrue(
            OrderItem.objects.filter(order=self.order, product=self.product).exists(),
        )
        self.assertFalse(CartItem.objects.filter(pk=cart_item.pk).exists())

    def test_product_without_order_history_is_deleted_permanently(self):
        product = Product.objects.create(
            category=self.category,
            image='products/unused.jpg',
            name='Produit jamais commandé',
            description='Aucune commande ne référence ce produit.',
            price='5.00',
            quantity=5,
            is_available=True,
        )

        response = self.client.post(
            reverse('management:del_product'),
            {'slug': product.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['archived'])
        self.assertFalse(Product.objects.filter(pk=product.pk).exists())

    def test_archived_product_is_not_available_in_public_catalog_or_search(self):
        self.client.post(
            reverse('management:del_product'),
            {'slug': self.product.slug},
        )

        catalog_response = self.client.get(reverse('catalog:all_products_view'))
        detail_response = self.client.get(
            reverse('catalog:product_detail', args=[self.product.slug]),
        )
        self.client.force_login(self.customer)
        search_response = self.client.get(
            reverse('search:products'),
            {'q': self.product.name, 'staff_manager': 'True'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertEqual(list(catalog_response.context['products']), [])
        self.assertEqual(detail_response.status_code, 404)
        self.assertNotIn(self.product.name, search_response.json()['html'])

    def test_archived_product_cannot_be_added_to_cart(self):
        self.client.post(
            reverse('management:del_product'),
            {'slug': self.product.slug},
        )

        response = self.client.post(
            reverse('cart:add_to_cart', args=[self.product.slug]),
        )

        self.assertFalse(response.json()['success'])
        self.assertFalse(CartItem.objects.filter(product=self.product).exists())

    def test_archived_product_in_an_existing_order_can_still_be_confirmed(self):
        self.client.post(
            reverse('management:del_product'),
            {'slug': self.product.slug},
        )

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CONFIRMED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)

    def test_product_cannot_be_deleted_by_staff_without_superuser_rights(self):
        staff_user = get_user_model().objects.create_user(
            username='product-staff',
            email='product-staff@example.com',
            password='test-password',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.post(
            reverse('management:del_product'),
            {'slug': self.product.slug},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_product_delete_requires_post_and_valid_slug(self):
        get_response = self.client.get(reverse('management:del_product'))
        empty_slug_response = self.client.post(
            reverse('management:del_product'),
            {'slug': ''},
        )
        missing_product_response = self.client.post(
            reverse('management:del_product'),
            {'slug': 'unknown-product'},
        )

        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(empty_slug_response.status_code, 400)
        self.assertEqual(missing_product_response.status_code, 404)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_staff_without_superuser_rights_cannot_delete_category(self):
        staff_user = get_user_model().objects.create_user(
            username='category-staff',
            email='category-staff@example.com',
            password='test-password',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.post(
            reverse('management:del_category'),
            {'slug': self.category.slug},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())

    def test_management_category_search_returns_product_rows_for_tbody(self):
        response = self.client.get(
            reverse('search:products'),
            {'staff_manager': 'True', 'category': self.category.slug},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('<tr class="product_from_manager"', response.json()['html'])
        self.assertIn(self.product.name, response.json()['html'])

    def test_manager_can_filter_archived_products(self):
        self.product.is_archived = True
        self.product.save(update_fields=['is_archived'])

        archived_response = self.client.get(
            reverse('search:products'),
            {'staff_manager': 'True', 'is_archived': 'yes'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        non_archived_response = self.client.get(
            reverse('search:products'),
            {'staff_manager': 'True', 'is_archived': 'no'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertIn(self.product.name, archived_response.json()['html'])
        self.assertNotIn(self.product.name, non_archived_response.json()['html'])

    def test_public_search_does_not_render_archived_filter(self):
        response = self.client.get(reverse('catalog:all_products_view'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="is_archived"')

    def test_customer_order_history_filters_only_their_own_orders(self):
        own_confirmed_order = Order.objects.create(
            user=self.customer,
            first_name='Test',
            last_name='Client',
            email='test@example.com',
            phone='000000002',
            address='Adresse de test',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.CONFIRMED,
        )
        Order.objects.create(
            user=self.other_customer,
            first_name='Autre',
            last_name='Client',
            email='other@example.com',
            phone='000000003',
            address='Adresse de test',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.CONFIRMED,
        )
        self.client.force_login(self.customer)

        response = self.client.get(
            reverse('order:orders_history'),
            {'status': Order.Status.CONFIRMED},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['orders']),
            [own_confirmed_order],
        )

    def test_invalid_order_status_filter_returns_no_orders(self):
        response = self.client.get(
            reverse('management:management_order_list'),
            {'status': 'not-a-status'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context['orders'], [])
        self.assertContains(response, 'Select a valid choice')

    def test_pending_order_can_be_cancelled_without_changing_stock(self):
        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CANCELLED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        self.assertEqual(self.product.quantity, 33)
        self.assertFalse(self.order.stock_deducted)

    def test_cancelled_order_can_return_to_pending_without_changing_stock(self):
        self.order.status = Order.Status.CANCELLED
        self.order.save(update_fields=['status'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.PENDING},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.PENDING)
        self.assertEqual(self.product.quantity, 33)

    def test_reactivated_order_deducts_stock_again_when_reconfirmed(self):
        modify_status_url = reverse(
            'management:management_modify_status_order',
            args=[self.order.pk],
        )

        # La confirmation initiale réserve trois unités.
        self.client.post(modify_status_url, {'status': Order.Status.CONFIRMED})
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)

        # L'annulation restitue ces unités, puis la réactivation ne touche pas au stock.
        self.client.post(modify_status_url, {'status': Order.Status.CANCELLED})
        self.client.post(modify_status_url, {'status': Order.Status.PENDING})
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.quantity, 33)
        self.assertFalse(self.order.stock_deducted)

        # Une nouvelle confirmation contrôle puis déduit à nouveau la quantité.
        response = self.client.post(
            modify_status_url,
            {'status': Order.Status.CONFIRMED},
        )
        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)

    def test_reconfirming_already_confirmed_order_does_not_deduct_stock_again(self):
        self.order.status = Order.Status.CONFIRMED
        self.order.stock_deducted = True
        self.order.save(update_fields=['status', 'stock_deducted'])
        self.product.quantity = 30
        self.product.save(update_fields=['quantity'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CONFIRMED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)

    def test_delivering_confirmed_order_does_not_change_stock(self):
        self.order.status = Order.Status.CONFIRMED
        self.order.stock_deducted = True
        self.order.save(update_fields=['status', 'stock_deducted'])
        self.product.quantity = 30
        self.product.save(update_fields=['quantity'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.DELIVERED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.status, Order.Status.DELIVERED)
        self.assertEqual(self.product.quantity, 30)
        self.assertTrue(self.order.stock_deducted)
        self.assertIsNotNone(self.order.delivered_at)

    def test_sales_page_lists_delivered_orders_and_totals_their_revenue(self):
        delivered_order = Order.objects.create(
            user=self.other_customer,
            first_name='Livré',
            last_name='Client',
            email='delivered@example.com',
            phone='000000004',
            address='Adresse livrée',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.DELIVERED,
            delivered_at=timezone.now(),
        )
        OrderItem.objects.create(
            order=delivered_order,
            product=self.product,
            product_name=self.product.name,
            unit_price='10.00',
            quantity=2,
        )

        response = self.client.get(reverse('management:management_sales'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['orders']), [delivered_order])
        self.assertEqual(response.context['revenue'], 20)
        self.assertContains(response, 'delivered@example.com')
        self.assertContains(response, 'Adresse livrée')
        self.assertContains(response, '000000004')

    def test_sales_page_requires_staff_access(self):
        self.client.force_login(self.customer)

        response = self.client.get(reverse('management:management_sales'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('catalog:home'))

    def test_dashboard_shows_store_statistics_and_management_links(self):
        delivered_order = Order.objects.create(
            user=self.other_customer,
            first_name='Livré',
            last_name='Client',
            email='dashboard@example.com',
            phone='000000008',
            address='Adresse du tableau de bord',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.DELIVERED,
            delivered_at=timezone.now(),
        )
        OrderItem.objects.create(
            order=delivered_order,
            product=self.product,
            product_name=self.product.name,
            unit_price='10.00',
            quantity=2,
        )

        response = self.client.get(reverse('management:management'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['product_count'], 1)
        self.assertEqual(response.context['category_count'], 1)
        self.assertEqual(response.context['order_count'], 2)
        self.assertEqual(response.context['pending_order_count'], 1)
        self.assertEqual(response.context['delivered_order_count'], 1)
        self.assertEqual(response.context['delivered_revenue'], 20)
        self.assertContains(response, reverse('management:management_product_list'))
        self.assertContains(response, reverse('management:management_category_list'))
        self.assertContains(response, reverse('management:management_order_list'))
        self.assertContains(response, reverse('management:management_sales'))

    def test_sales_page_filters_by_delivery_date_and_customer_search(self):
        matching_order = Order.objects.create(
            user=self.other_customer,
            first_name='Client recherché',
            last_name='Ventes',
            email='search-sales@example.com',
            phone='000000005',
            address='Adresse de recherche',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.DELIVERED,
            delivered_at=timezone.now(),
        )
        OrderItem.objects.create(
            order=matching_order,
            product=self.product,
            product_name=self.product.name,
            unit_price='10.00',
            quantity=2,
        )
        older_order = Order.objects.create(
            user=self.other_customer,
            first_name='Client ancien',
            last_name='Ventes',
            email='older-sales@example.com',
            phone='000000006',
            address='Adresse ancienne',
            city='Ville test',
            quartier='Quartier test',
            status=Order.Status.DELIVERED,
            delivered_at=timezone.now() - timedelta(days=10),
        )
        OrderItem.objects.create(
            order=older_order,
            product=self.product,
            product_name=self.product.name,
            unit_price='50.00',
            quantity=1,
        )

        response = self.client.get(
            reverse('management:management_sales'),
            {
                'date_from': timezone.localdate().isoformat(),
                'date_to': timezone.localdate().isoformat(),
                'search': 'search-sales@example.com',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['orders']), [matching_order])
        self.assertEqual(response.context['revenue'], 20)

    def test_sales_page_paginates_but_totals_all_filtered_orders(self):
        for order_number in range(11):
            delivered_order = Order.objects.create(
                user=self.customer,
                first_name='Pagination',
                last_name=f'Client {order_number}',
                email=f'pagination-{order_number}@example.com',
                phone='000000007',
                address='Adresse de test',
                city='Ville test',
                quartier='Quartier test',
                status=Order.Status.DELIVERED,
                delivered_at=timezone.now(),
            )
            OrderItem.objects.create(
                order=delivered_order,
                product=self.product,
                product_name=self.product.name,
                unit_price='1.00',
                quantity=1,
            )

        response = self.client.get(
            reverse('management:management_sales'),
            {'search': 'Pagination'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['orders']), 10)
        self.assertEqual(response.context['revenue'], 11)
        self.assertContains(response, '?search=Pagination&amp;page=2')

        second_page = self.client.get(
            reverse('management:management_sales'),
            {'search': 'Pagination', 'page': 2},
        )
        self.assertEqual(len(second_page.context['orders']), 1)
        self.assertEqual(second_page.context['revenue'], 11)

    def test_delivered_order_is_final(self):
        self.order.status = Order.Status.DELIVERED
        self.order.stock_deducted = True
        self.order.save(update_fields=['status', 'stock_deducted'])

        response = self.client.post(
            reverse(
                'management:management_modify_status_order',
                args=[self.order.pk],
            ),
            {'status': Order.Status.CANCELLED},
        )

        self.product.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.order.status, Order.Status.DELIVERED)
        self.assertEqual(self.product.quantity, 33)
        self.assertTrue(self.order.stock_deducted)
