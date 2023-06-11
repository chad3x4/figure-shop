import tempfile
from pathlib import Path

from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Cart, CartFigures, Figure, Notification, Order, User


class ShopTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.enterClassContext(override_settings(MEDIA_ROOT=folder.name))
        Image.new('RGB', (900, 600), 'red').save(Path(folder.name) / 'a.png')

    def setUp(self):
        self.user = User.objects.create_user('an', password='mat-khau-thu-1')
        self.other = User.objects.create_user('binh', password='mat-khau-thu-2')
        self.figure = Figure.objects.create(name='Gundam', price=1500000, in_stock=3, cover='a.png', description='x')

    def add(self, quantity=1):
        return self.client.post(reverse('cart_add', args=[self.figure.id]), {'quantity': quantity})

    def order(self, **data):
        return self.client.post(reverse('create_order'), {
            'receiver-name': 'An', 'to-address': 'Hà Nội', 'payment-mode': 'vcb', **data})

    def test_public_pages(self):
        note = Notification.objects.create(name='Tin', content='x')
        urls = [reverse(n) for n in ('home', 'figures', 'notifications', 'about', 'signin', 'signup')]
        urls += [reverse('figure_detail', args=[self.figure.id]), reverse('notification_detail', args=[note.id]),
                 reverse('figure_search') + '?keyword=gun&sort=price&page=9']
        for user in (None, self.user):
            if user:
                self.client.force_login(user)
                urls = [u for u in urls if u != reverse('signin')] + [reverse('cart'), reverse('orders')]
            for url in urls:
                with self.subTest(url=url, user=user):
                    self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(reverse('figure_detail', args=[12345])).status_code, 404)

    def test_thumbnail_is_created_and_small(self):
        self.assertContains(self.client.get(reverse('figures')), 'cache/a-png-480.webp')
        with Image.open(default_storage.path('cache/a-png-480.webp')) as picture:
            self.assertEqual(picture.size, (480, 320))

    def test_missing_cover_does_not_break_page(self):
        Figure.objects.update(cover='missing.png')
        self.assertContains(self.client.get(reverse('figures')), 'missing.png')

    def test_signup_then_signin(self):
        data = {'username': 'chi', 'fname': 'Lê', 'lname': 'Chi', 'mail': 'chi@example.com',
                'password': 'mo-hinh-2026', 'cfpassword': 'mo-hinh-2026'}
        self.assertContains(self.client.post(reverse('create_user'), {**data, 'cfpassword': 'x'}), 'không trùng khớp')
        self.assertContains(self.client.post(reverse('create_user'), {**data, 'username': 'an'}), 'đã được sử dụng')
        self.assertContains(self.client.post(reverse('create_user'), {**data, 'password': '123', 'cfpassword': '123'}), 'role="alert"')
        self.assertRedirects(self.client.post(reverse('create_user'), data), reverse('signin'))
        self.assertTrue(Cart.objects.filter(user__username='chi').exists())
        login = {'username': 'chi', 'password': 'mo-hinh-2026'}
        self.assertRedirects(self.client.post(reverse('authenticate'), {**login, 'next': '//evil.example/'}), '/')

    def test_cart_never_exceeds_stock(self):
        self.client.force_login(self.user)
        self.add(2)
        self.add(5)
        line = CartFigures.objects.get()
        self.assertEqual(line.quantity, 3)
        self.client.post(reverse('cart_update', args=[self.figure.id]), {'quantity': 0})
        self.assertFalse(CartFigures.objects.exists())

    def test_order(self):
        self.client.force_login(self.user)
        self.add(2)
        self.assertContains(self.client.get(reverse('purchase')), '3.000.000')
        self.assertRedirects(self.order(**{'to-address': ''}), reverse('purchase'))
        self.assertEqual(self.client.get(reverse('create_order')).status_code, 405)
        self.assertFalse(Order.objects.exists())
        response = self.order()
        order = Order.objects.get()
        self.assertRedirects(response, reverse('order_detail', args=[order.id]))
        self.assertEqual((order.total_payment, order.payment_method), (3000000, 'vcb'))
        self.assertEqual(order.ordersfigures_set.get().quantity, 2)
        self.figure.refresh_from_db()
        self.assertEqual(self.figure.in_stock, 1)
        self.assertFalse(CartFigures.objects.exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.id])).status_code, 404)

    def test_order_refused_when_stock_ran_out(self):
        self.client.force_login(self.user)
        self.add(3)
        Figure.objects.update(in_stock=1)
        self.assertRedirects(self.order(), reverse('cart'))
        self.assertFalse(Order.objects.exists())

    def test_admin_pages_need_permission(self):
        for name in ('statistics', 'modes'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)
        self.client.force_login(User.objects.create_superuser('chu', password='mat-khau-thu-3'))
        Order.objects.create(user=self.user, to_address='x', total_payment=700000)
        self.assertContains(self.client.get(reverse('statistics')), '700.000')
        for url in (reverse('modes'), reverse('admin:index'), reverse('admin:figures_figure_change', args=[self.figure.id]),
                    reverse('admin:figures_notification_add'), reverse('admin:figures_order_changelist')):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_list_query_count_does_not_grow(self):
        for i in range(8):
            Figure.objects.create(name=f'F{i}', price=1, in_stock=1, cover='a.png', description='x')
        with self.assertNumQueries(2):
            self.client.get(reverse('figures'))
