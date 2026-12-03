"""End-to-end tests for NIRAMOY roles, Google Allauth integration, REST APIs, and WebSockets."""
from types import SimpleNamespace
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TestCase, Client, RequestFactory, override_settings
from django.urls import reverse
from django.core.management import call_command
from django.contrib.auth.models import User
from django.utils import timezone
from config.asgi import application
from modules.accounts.models import UserProfile, HealthProfile, DietitianProfile
from modules.accounts.adapters import NiramoySocialAccountAdapter, get_redirect_url_for_user, resolve_role_for_email
from modules.blog.models import BlogPost
from modules.communication.models import Conversation, ChatMessage
from modules.health.models import MealEntry


class NiramoyWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_niramoy')

    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

    def test_allauth_google_login_page_redirects_to_google(self):
        res = self.client.get('/accounts/google/login/')
        self.assertEqual(res.status_code, 302)
        self.assertIn('accounts.google.com', res['Location'])

    def test_google_social_adapter_new_and_existing_users(self):
        adapter = NiramoySocialAccountAdapter()
        request = self.factory.get('/accounts/google/login/callback/')

        dietitian = User.objects.get(email='dietitian@smarthealth.demo')
        fake_social_existing = SimpleNamespace(
            is_existing=False,
            user=User(email='dietitian@smarthealth.demo'),
            account=SimpleNamespace(
                uid='google-uid-diet-1',
                extra_data={'email': 'dietitian@smarthealth.demo', 'name': 'Dr. Maya Chen', 'picture': 'https://example.com/maya.jpg'},
            ),
            connect=lambda req, u: None,
        )
        adapter.pre_social_login(request, fake_social_existing)
        self.assertEqual(User.objects.filter(email='dietitian@smarthealth.demo').count(), 1)
        dietitian.refresh_from_db()
        self.assertEqual(dietitian.profile.role, 'dietitian')
        self.assertEqual(dietitian.profile.avatar_url, 'https://example.com/maya.jpg')

        new_user = User.objects.create_user(username='google_new', email='newgoogle@example.com')
        fake_social_new = SimpleNamespace(
            is_existing=False,
            user=new_user,
            account=SimpleNamespace(
                uid='google-uid-new-1',
                extra_data={'email': 'newgoogle@example.com', 'name': 'Google User', 'picture': 'https://example.com/u.jpg'},
            ),
        )
        adapter._sync_google_profile(new_user, fake_social_new)
        self.assertEqual(new_user.profile.role, 'user')
        self.assertTrue(HealthProfile.objects.filter(user=new_user).exists())
        self.assertEqual(get_redirect_url_for_user(new_user), reverse('health:user_dashboard'))

    @override_settings()
    def test_frontend_url_oauth_redirect(self):
        import os
        old = os.environ.get('FRONTEND_URL')
        os.environ['FRONTEND_URL'] = 'https://niramoy-two.vercel.app'
        try:
            u = User.objects.get(email='user@smarthealth.demo')
            self.assertEqual(get_redirect_url_for_user(u), 'https://niramoy-two.vercel.app/dashboard.html')
            adm = User.objects.get(email='brainrot115599@gmail.com')
            self.assertEqual(get_redirect_url_for_user(adm), 'https://niramoy-two.vercel.app/admin-dashboard.html')
        finally:
            if old is None:
                os.environ.pop('FRONTEND_URL', None)
            else:
                os.environ['FRONTEND_URL'] = old

    def test_unapproved_dietitian_blocked_from_blog_manage_and_cannot_register_admin(self):
        reg = self.client.post('/api/auth/register/', {
            'full_name': 'Pending Dietitian',
            'email': 'pending.diet@example.com',
            'password': 'password123',
            'role': 'dietitian',
        }, content_type='application/json')
        self.assertEqual(reg.status_code, 201)
        data = reg.json()
        self.assertEqual(data['profile']['role'], 'dietitian')
        self.assertFalse(data['dietitian_profile']['is_verified'])

        api_res = self.client.get('/api/blog/manage/')
        self.assertEqual(api_res.status_code, 403)

        self.client.post('/api/auth/register/', {
            'full_name': 'Fake Admin',
            'email': 'fakeadmin@example.com',
            'password': 'password123',
            'role': 'admin',
        }, content_type='application/json')
        u = User.objects.get(email='fakeadmin@example.com')
        self.assertEqual(u.profile.role, 'user')

    def test_user_dietitian_admin_rest_apis(self):
        csrf_res = self.client.get('/api/auth/csrf/')
        self.assertEqual(csrf_res.status_code, 200)
        self.assertIn('csrfToken', csrf_res.json())

        # User login and APIs
        self.client.login(username='alex', password='user123')
        for path in [
            '/api/auth/me/', '/api/auth/health-profile/',
            '/api/dashboard/summary/', '/api/meals/', '/api/foods/',
            '/api/water/', '/api/sleep/', '/api/weight/',
            '/api/diet-plans/my-plan/', '/api/blog/published/',
            '/api/notifications/', '/api/conversations/', '/api/conversations/partners/',
            '/api/reports/weekly/', '/api/reports/monthly/',
        ]:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, f"User API failed on {path}")

        # Calorie exceeded detection via custom meal API
        self.client.post('/api/meals/', {
            'meal_type': 'dinner',
            'food_name': 'Cheese burger & fries',
            'quantity_g': 300,
            'calories': 1500,
            'date': timezone.localdate().isoformat(),
        }, content_type='application/json')
        summary = self.client.get('/api/dashboard/summary/').json()
        self.assertTrue(summary['calories_exceeded'])
        self.assertGreaterEqual(summary['meals_logged'], 1)

        # Dietitian login & Blog CRUD
        self.client.login(username='drmaya', password='diet123')
        self.assertEqual(self.client.get('/api/dashboard/overview/').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/clients/').status_code, 200)
        created_post = self.client.post('/api/blog/manage/', {
            'title': 'Hydration Guide',
            'category': 'nutrition',
            'excerpt': 'Stay hydrated daily.',
            'content': 'Drink water regularly.',
            'status': 'published',
        }, content_type='application/json')
        self.assertEqual(created_post.status_code, 201)
        post_id = created_post.json()['id']
        self.assertTrue(BlogPost.objects.filter(id=post_id, status='published').exists())

        # Admin login & overview
        self.client.login(username='sysadmin', password='admin123')
        self.assertEqual(self.client.get('/api/dashboard/overview/').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/users/').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/dietitians/').status_code, 200)

    def test_second_admin_and_dietitian_domain_resolution(self):
        adm2 = User.objects.filter(email='brainrot115599@gmail.com').first()
        self.assertIsNotNone(adm2)
        self.assertEqual(adm2.profile.role, 'admin')

        self.assertEqual(resolve_role_for_email('student@bscse.uiu.ac.bd'), 'dietitian')
        adapter = NiramoySocialAccountAdapter()
        u = User.objects.create_user(username='uiu_diet', email='student@bscse.uiu.ac.bd')
        UserProfile.objects.create(user=u, role='user', full_name='UIU User')
        fake_social = SimpleNamespace(
            is_existing=True,
            user=u,
            account=SimpleNamespace(
                uid='google-uid-uiu-1',
                extra_data={'email': 'student@bscse.uiu.ac.bd', 'name': 'UIU Dietitian', 'picture': ''},
            ),
        )
        adapter._sync_google_profile(u, fake_social)
        u.profile.refresh_from_db()
        self.assertEqual(u.profile.role, 'dietitian')
        self.assertTrue(DietitianProfile.objects.filter(user=u).exists())

    def test_websocket_chat_consumer(self):
        alex = User.objects.get(username='alex')
        maya = User.objects.get(username='drmaya')
        conv, _ = Conversation.objects.get_or_create(user=alex, dietitian=maya)
        self.client.login(username='alex', password='user123')
        session_id = self.client.cookies['sessionid'].value

        async def run_ws():
            communicator = WebsocketCommunicator(
                application,
                f'/ws/chat/{conv.id}/',
                headers=[
                    (b'origin', b'https://niramoy-two.vercel.app'),
                    (b'cookie', f'sessionid={session_id}'.encode()),
                ],
            )
            connected, _ = await communicator.connect()
            self.assertTrue(connected)
            await communicator.send_json_to({'message': 'Hello via WS'})
            event = await communicator.receive_json_from()
            self.assertEqual(event['type'], 'chat_message')
            self.assertEqual(event['message'], 'Hello via WS')
            await communicator.disconnect()

        async_to_sync(run_ws)()
        self.assertTrue(ChatMessage.objects.filter(conversation=conv, content='Hello via WS').exists())
