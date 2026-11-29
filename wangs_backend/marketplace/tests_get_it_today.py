from datetime import datetime, time, timezone as dt_timezone
from decimal import Decimal
from unittest.mock import patch
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from marketplace.models import (
    Cart,
    CartItem,
    Category,
    CommissionSetting,
    ManufacturerProfile,
    Order,
    OrderItem,
    Product,
    ProductReview,
    User,
)
from marketplace.serializers import ProductListSerializer
from marketplace.services import OrderService


class GetItTodayAndFreeDeliveryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.commission_setting = CommissionSetting.objects.create(
            default_commission_rate=Decimal('10.00'),
            customer_platform_fee=Decimal('10.00'),
            default_delivery_fee=Decimal('60.00'),
            free_delivery_threshold=Decimal('1500.00'),
        )
        self.admin_user = User.objects.create_superuser(
            username='admin_git',
            email='admin_git@wangs.in',
            password='pass1234',
            role=User.Role.ADMIN,
        )
        self.customer_user = User.objects.create_user(
            username='cust_git',
            email='cust_git@wangs.in',
            password='pass1234',
            role=User.Role.CUSTOMER,
        )
        self.seller_user = User.objects.create_user(
            username='seller_git',
            email='seller_git@wangs.in',
            password='pass1234',
            role=User.Role.MANUFACTURER,
        )
        self.seller = ManufacturerProfile.objects.create(
            user=self.seller_user,
            business_name='Kohima Kitchen',
            slug='kohima-kitchen',
            contact_email='seller_git@wangs.in',
            contact_phone='9876500001',
            business_address='Main Town, Kohima',
            location_district='Kohima, Nagaland',
            postal_code='797001',
            status=ManufacturerProfile.Status.APPROVED,
            same_day_enabled=True,
            same_day_dispatch_town='Kohima',
            same_day_dispatch_district='Kohima',
            same_day_dispatch_state='Nagaland',
            same_day_covered_towns=['Kohima'],
            same_day_covered_pincodes=['797001'],
            same_day_cutoff_time=time(23, 59),
        )
        self.category = Category.objects.create(name='Pork Pickle', slug='pork-pickle')
        self.product = Product.objects.create(
            manufacturer=self.seller,
            category=self.category,
            title='Smoked Pork Pickle',
            slug='smoked-pork-pickle',
            description='Authentic homemade smoked pork pickle.',
            price=Decimal('320.00'),
            mrp=Decimal('350.00'),
            weight_grams=250,
            stock_quantity=10,
            status=Product.Status.APPROVED,
            is_active=True,
            same_day_eligible=True,
        )

    def _create_same_day_order(self):
        cart = Cart.objects.create(user=self.customer_user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        cart_items = list(cart.items.select_related('product', 'product__manufacturer').all())
        morning_utc = datetime(2026, 11, 28, 4, 30, tzinfo=dt_timezone.utc)
        with patch('marketplace.same_day_service.timezone.now', return_value=morning_utc):
            return OrderService.create_order_from_cart(
                user=self.customer_user,
                customer_details={
                    'name': 'Tester',
                    'email': 'cust_git@wangs.in',
                    'phone': '9876500002',
                },
                shipping_details={
                    'address_line1': 'Hill View',
                    'address_line2': '',
                    'city': 'Kohima',
                    'state': 'Nagaland',
                    'postal_code': '797001',
                    'delivery_method': 'SAME_DAY',
                },
                cart_items=cart_items,
                requested_method='SAME_DAY',
            )

    def test_same_day_order_blocks_payment_until_seller_quote_and_customer_accept(self):
        order = self._create_same_day_order()
        self.assertEqual(order.same_day_fee_status, Order.SameDayFeeStatus.PENDING_SELLER_QUOTE)
        self.assertEqual(order.delivery_fee, Decimal('0.00'))

        # Payment blocked before seller quote
        self.client.force_authenticate(user=self.customer_user)
        resp = self.client.post('/api/payments/create-order/', {'order_number': order.order_number}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resp.data['same_day_fee_status'], Order.SameDayFeeStatus.PENDING_SELLER_QUOTE)

        # Customer cannot accept before seller submits fee
        resp = self.client.post(
            f'/api/orders/{order.order_number}/same-day-decision/',
            {'decision': 'accept'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Seller submits Get It Today delivery fee
        self.client.force_authenticate(user=self.seller_user)
        resp = self.client.post(
            '/api/manufacturer/orders/same-day-fee/',
            {'order_number': order.order_number, 'delivery_fee': '70.00', 'notes': 'Local rider'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.same_day_fee_status, Order.SameDayFeeStatus.SELLER_QUOTED)
        self.assertEqual(order.delivery_fee, Decimal('70.00'))
        # 2 * 320 + 10 platform + 70 delivery = 720
        self.assertEqual(order.total_amount, Decimal('720.00'))

        # Payment still blocked until customer explicitly accepts
        self.client.force_authenticate(user=self.customer_user)
        resp = self.client.post('/api/payments/create-order/', {'order_number': order.order_number}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resp.data['same_day_fee_status'], Order.SameDayFeeStatus.SELLER_QUOTED)

        # Customer accepts fee
        resp = self.client.post(
            f'/api/orders/{order.order_number}/same-day-decision/',
            {'decision': 'accept'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.same_day_fee_status, Order.SameDayFeeStatus.CUSTOMER_ACCEPTED)

        # Seller cannot change fee after customer acceptance
        self.client.force_authenticate(user=self.seller_user)
        resp = self.client.post(
            '/api/manufacturer/orders/same-day-fee/',
            {'order_number': order.order_number, 'delivery_fee': '150.00'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Admin can monitor Get It Today requests
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.get('/api/admin/same-day-requests/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 1)
        self.assertEqual(resp.data['requests'][0]['order_number'], order.order_number)
        self.assertEqual(resp.data['requests'][0]['delivery_fee'], '70.00')

        # Admin audit logs include both Seller and Customer actions with actor_role
        seller_logs = self.client.get('/api/admin/audit-logs/?role=SELLER')
        self.assertEqual(seller_logs.status_code, status.HTTP_200_OK)
        self.assertTrue(any(l['action'] == 'SELLER_SAME_DAY_FEE_QUOTED' and l['actor_role'] == 'SELLER' for l in seller_logs.data))

        customer_logs = self.client.get('/api/admin/audit-logs/?role=CUSTOMER')
        self.assertEqual(customer_logs.status_code, status.HTTP_200_OK)
        self.assertTrue(any(l['action'] == 'CUSTOMER_SAME_DAY_FEE_ACCEPTED' and l['actor_role'] == 'CUSTOMER' for l in customer_logs.data))

    def test_customer_cancel_restores_stock_and_blocks_payment(self):
        order = self._create_same_day_order()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)

        self.client.force_authenticate(user=self.customer_user)
        resp = self.client.post(
            f'/api/orders/{order.order_number}/same-day-decision/',
            {'decision': 'cancel'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.same_day_fee_status, Order.SameDayFeeStatus.CUSTOMER_REJECTED)
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(self.product.stock_quantity, 10)

        # Payment blocked on cancelled request
        resp = self.client.post('/api/payments/create-order/', {'order_number': order.order_number}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_free_delivery_badge_only_when_genuinely_eligible(self):
        data = ProductListSerializer(self.product).data
        self.assertFalse(data['is_free_delivery'])
        self.assertTrue(data['same_day_eligible'])
        self.assertEqual(Decimal(str(data['price'])), Decimal('320.00'))

    def test_admin_delete_seller_preserves_order_history_and_logs_audit(self):
        self.seller.contact_email = 'deleted_notify@gmail.com'
        self.seller.save(update_fields=['contact_email'])
        order = self._create_same_day_order()

        # Non-admin cannot delete a seller
        self.client.force_authenticate(user=self.customer_user)
        unauth_resp = self.client.delete(f'/api/admin/manufacturers/{self.seller.id}/')
        self.assertEqual(unauth_resp.status_code, status.HTTP_403_FORBIDDEN)

        # Admin soft-deletes seller
        self.client.force_authenticate(user=self.admin_user)
        with patch('marketplace.resend_service.dispatch_email', return_value=(True, {'ok': True})) as mock_del_mail:
            resp = self.client.delete(f'/api/admin/manufacturers/{self.seller.id}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Soft-delete DB state & product deactivation & historical order preservation
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.is_deleted)
        self.assertIsNotNone(self.seller.deleted_at)
        self.assertEqual(self.seller.deleted_by_id, self.admin_user.id)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_active)
        self.seller_user.refresh_from_db()
        self.assertFalse(self.seller_user.can_sell)
        self.assertFalse(self.seller_user.is_active)
        self.assertTrue(Order.objects.filter(id=order.id).exists())
        self.assertEqual(order.items.first().manufacturer_id, self.seller.id)

        # Excluded from All Statuses, individual status filters, search, public brands, products, and metrics
        for qs in ('', '?status=APPROVED', '?status=PENDING', '?status=REJECTED', '?status=SUSPENDED', '?search=Kohima'):
            list_resp = self.client.get(f'/api/admin/manufacturers/{qs}')
            self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
            self.assertFalse(any(m['id'] == self.seller.id for m in list_resp.data))

        brands_resp = self.client.get('/api/brands/')
        self.assertFalse(any(b['id'] == self.seller.id for b in brands_resp.data))
        prods_resp = self.client.get('/api/products/')
        self.assertEqual(len(prods_resp.data.get('results', prods_resp.data)), 0)

        # Second delete returns 404
        resp_again = self.client.delete(f'/api/admin/manufacturers/{self.seller.id}/')
        self.assertEqual(resp_again.status_code, status.HTTP_404_NOT_FOUND)

        # Deleted seller cannot log in
        self.client.logout()
        login_resp = self.client.post('/api/auth/login/', {'username': 'seller_git', 'password': 'pass1234'}, format='json')
        self.assertEqual(login_resp.status_code, status.HTTP_403_FORBIDDEN)

        # Audit log & removal email verified
        self.client.force_authenticate(user=self.admin_user)
        logs = self.client.get('/api/admin/audit-logs/?role=ADMIN')
        self.assertTrue(any(l['action'] == 'ADMIN_SELLER_DELETED' for l in logs.data))
        sent_to = {call.args[0] for call in mock_del_mail.call_args_list}
        self.assertIn('deleted_notify@gmail.com', sent_to)

        # Running seed_wangs_data after deletion must NOT recreate demo sellers
        from django.core.management import call_command
        call_command('seed_wangs_data')
        self.assertFalse(ManufacturerProfile.objects.filter(slug='dzuko-valley-artisans').exists())

    def test_seller_multiple_notification_emails_receive_order_fulfillment_and_admin_updates(self):
        self.client.force_authenticate(user=self.seller_user)
        resp = self.client.patch(
            '/api/manufacturer/profile/',
            {
                'contact_email': 'primary@gmail.com',
                'notification_emails': ['second@gmail.com', 'third@yahoo.com'],
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.seller.refresh_from_db()
        emails = self.seller.get_notification_emails()
        self.assertIn('primary@gmail.com', emails)
        self.assertIn('second@gmail.com', emails)
        self.assertIn('third@yahoo.com', emails)

        order = self._create_same_day_order()
        item = order.items.first()

        # Fulfillment updates (PACKED, DISPATCHED, DELIVERED) notify all seller email accounts
        with patch('marketplace.resend_service.dispatch_email', return_value=(True, {'ok': True})) as mock_dispatch:
            for st in ('PACKED', 'DISPATCHED', 'DELIVERED'):
                r = self.client.patch(
                    '/api/manufacturer/orders/',
                    {'order_item_id': item.id, 'fulfillment_status': st},
                    format='json',
                )
                self.assertEqual(r.status_code, status.HTTP_200_OK)

            sent_to = {call.args[0] for call in mock_dispatch.call_args_list}
            self.assertIn('primary@gmail.com', sent_to)
            self.assertIn('second@gmail.com', sent_to)
            self.assertIn('third@yahoo.com', sent_to)

        # Admin status update to seller also notifies all seller email accounts
        self.client.force_authenticate(user=self.admin_user)
        with patch('marketplace.resend_service.dispatch_email', return_value=(True, {'ok': True})) as mock_admin_dispatch:
            r_adm = self.client.post(
                f'/api/admin/manufacturers/{self.seller.id}/update_status/',
                {'status': 'SUSPENDED', 'admin_review_notes': 'Temp review'},
                format='json',
            )
            self.assertEqual(r_adm.status_code, status.HTTP_200_OK)
            adm_sent_to = {call.args[0] for call in mock_admin_dispatch.call_args_list}
            self.assertIn('primary@gmail.com', adm_sent_to)
            self.assertIn('second@gmail.com', adm_sent_to)
            self.assertIn('third@yahoo.com', adm_sent_to)

    def test_admin_and_vendor_reviews_endpoints(self):
        other_user = User.objects.create_user(
            username='other_seller', email='other@gmail.com', password='pass1234', role=User.Role.MANUFACTURER
        )
        other_seller = ManufacturerProfile.objects.create(
            user=other_user,
            business_name='Other Kitchen',
            slug='other-kitchen',
            contact_email='other@gmail.com',
            contact_phone='9876500099',
            business_address='Dimapur',
            postal_code='797112',
            status=ManufacturerProfile.Status.APPROVED,
        )
        other_prod = Product.objects.create(
            manufacturer=other_seller,
            category=self.category,
            title='Bamboo Shoot Pickle',
            slug='bamboo-shoot-pickle',
            description='Authentic bamboo shoot.',
            price=Decimal('250.00'),
            weight_grams=250,
            stock_quantity=5,
            status=Product.Status.APPROVED,
            is_active=True,
        )
        r1 = ProductReview.objects.create(
            product=self.product,
            user=self.customer_user,
            author_name='Ato',
            rating=5,
            title='Delicious',
            comment='Great taste!',
            is_verified_buyer=True,
        )
        r2 = ProductReview.objects.create(
            product=other_prod,
            user=self.customer_user,
            author_name='Kivi',
            rating=4,
            title='Nice',
            comment='Good!',
            is_verified_buyer=True,
        )

        # Vendor sees ONLY reviews on their own products
        self.client.force_authenticate(user=self.seller_user)
        v_resp = self.client.get('/api/manufacturer/reviews/')
        self.assertEqual(v_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(v_resp.data['total_reviews'], 1)
        self.assertEqual(v_resp.data['reviews'][0]['id'], r1.id)
        self.assertEqual(v_resp.data['reviews'][0]['seller_name'], 'Kohima Kitchen')

        # Admin sees ALL reviews across all sellers
        self.client.force_authenticate(user=self.admin_user)
        a_resp = self.client.get('/api/admin/reviews/')
        self.assertEqual(a_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(a_resp.data['total_reviews'], 2)
        ids = {r['id'] for r in a_resp.data['reviews']}
        self.assertEqual(ids, {r1.id, r2.id})

        # Admin can delete a review
        d_resp = self.client.delete(f'/api/admin/reviews/{r2.id}/')
        self.assertEqual(d_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ProductReview.objects.filter(id=r2.id).exists())

    def test_admin_clear_orders_data_requires_confirm_and_clears_orders_and_logs(self):
        self._create_same_day_order()
        self.client.force_authenticate(user=self.admin_user)

        bad_resp = self.client.post('/api/admin/clear-orders-data/', {'confirm_text': 'NOPE'}, format='json')
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 1)

        ok_resp = self.client.post(
            '/api/admin/clear-orders-data/',
            {'confirm_text': 'CLEAR', 'include_reviews': True},
            format='json',
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.assertTrue(User.objects.filter(id=self.admin_user.id).exists())
