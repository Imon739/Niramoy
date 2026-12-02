"""End-to-end tests for NIRAMOY roles, Google Allauth integration, landing page, and APIs."""
from types import SimpleNamespace
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TestCase, Client, RequestFactory, override_settings
from django.urls import reverse
from django.core.management import call_command
from django.contrib.auth.models import User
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

    def test_landing_and_login_pages(self):
        # Landing page renders without Quick Login and with Login/Register buttons
        res = self.client.get(reverse('accounts:home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Login')
        self.assertContains(res, 'Register')
        self.assertNotContains(res, 'Quick Login')
        self.assertNotContains(res, 'user@smarthealth.demo')

        # Login page has Continue with Google pointing to Allauth endpoint and no pre-filled demo creds
        login_res = self.client.get(reverse('accounts:login'))
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Continue with Google')
        self.assertContains(login_res, '/accounts/google/login/')
        self.assertNotContains(login_res, 'user@smarthealth.demo')
        self.assertNotContains(login_res, 'user123')

    def test_allauth_google_login_page_redirects_to_google(self):
        res = self.client.get('/accounts/google/login/')
        self.assertEqual(res.status_code, 302)
        self.assertIn('accounts.google.com', res['Location'])

    def test_google_social_adapter_new_and_existing_users(self):
        adapter = NiramoySocialAccountAdapter()
        request = self.factory.get('/accounts/google/login/callback/')

        # 1. Existing user with same email links without duplicate User or changing role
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

        # 2. New Google user gets default 'user' role and HealthProfile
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

    def test_unapproved_dietitian_blocked_from_dashboard_and_api(self):
        # Register as Dietitian -> redirected to pending approval and blocked from Dietitian dashboard
        res = self.client.post(reverse('accounts:register'), {
            'name': 'Pending Dietitian',
            'email': 'pending.diet@example.com',
            'password': 'password123',
            'password_confirm': 'password123',
            'role': 'Dietitian',
        })
        self.assertRedirects(res, reverse('accounts:pending_approval'))

        dash_res = self.client.get(reverse('health:dietitian_dashboard'))
        self.assertRedirects(dash_res, reverse('accounts:pending_approval'))

        api_res = self.client.get('/api/blog/manage/')
        self.assertEqual(api_res.status_code, 403)

    def test_cannot_register_as_admin(self):
        self.client.post(reverse('accounts:register'), {
            'name': 'Fake Admin',
            'email': 'fakeadmin@example.com',
            'password': 'password123',
            'password_confirm': 'password123',
            'role': 'Admin',
        })
        u = User.objects.get(email='fakeadmin@example.com')
        self.assertEqual(u.profile.role, 'user')

    def test_login_and_user_pages(self):
        res = self.client.post(reverse('accounts:login'), {
            'email': 'user@smarthealth.demo',
            'password': 'user123',
        })
        self.assertRedirects(res, reverse('health:user_dashboard'))

        for url_name in [
            'health:user_dashboard', 'health:health_profile', 'health:meal_tracking',
            'health:water_tracking', 'health:sleep_tracking', 'health:weight_tracking',
            'health:settings', 'nutrition:nutrition', 'blog:health_blog',
            'reports:reports', 'communication:chat',
        ]:
            r = self.client.get(reverse(url_name))
            self.assertEqual(r.status_code, 200, f"Failed on {url_name}")

        self.assertEqual(self.client.get(reverse('health:admin_dashboard')).status_code, 302)
        self.assertEqual(self.client.get(reverse('health:dietitian_dashboard')).status_code, 302)

    def test_calorie_exceeded_detection(self):
        self.client.login(username='alex', password='user123')
        self.client.post(reverse('health:add_meal'), {
            'type': 'Dinner',
            'food': 'Cheese burger & fries',
            'qty': '1 meal',
            'calories': '1500',
        })
        res = self.client.get(reverse('health:user_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context['calories_exceeded'])
        self.assertContains(res, 'Limit exceeded')

    def test_dietitian_and_admin_pages(self):
        self.client.login(username='drmaya', password='diet123')
        for url_name in [
            'health:dietitian_dashboard', 'accounts:dietitian_users',
            'nutrition:meal_plans', 'blog:blog_management',
            'communication:messages', 'accounts:dietitian_profile_settings',
        ]:
            r = self.client.get(reverse(url_name))
            self.assertEqual(r.status_code, 200, f"Failed on {url_name}")

        self.client.login(username='sysadmin', password='admin123')
        for url_name in [
            'health:admin_dashboard', 'accounts:admin_users',
            'accounts:admin_dietitians', 'health:food_database',
            'reports:admin_reports', 'health:admin_settings',
        ]:
            r = self.client.get(reverse(url_name))
            self.assertEqual(r.status_code, 200, f"Failed on {url_name}")

    def test_rest_api_endpoints(self):
        self.client.login(username='alex', password='user123')
        for path in [
            '/api/auth/me/', '/api/auth/health-profile/',
            '/api/dashboard/summary/', '/api/meals/', '/api/foods/',
            '/api/water/', '/api/sleep/', '/api/weight/',
            '/api/diet-plans/my-plan/', '/api/blog/published/',
            '/api/notifications/', '/api/reports/weekly/',
        ]:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, f"API failed on {path}")

    def test_second_admin_email_and_blog_and_meal_edit(self):
        # 2nd admin email recognized from env
        adm2 = User.objects.filter(email='brainrot115599@gmail.com').first()
        self.assertIsNotNone(adm2)
        self.assertEqual(adm2.profile.role, 'admin')
        self.assertEqual(get_redirect_url_for_user(adm2), reverse('health:admin_dashboard'))

        # Dietitian blog creation + publish + user search
        self.client.login(username='drmaya', password='diet123')
        self.client.post(reverse('blog:blog_management'), {
            'title': 'High Fiber Breakfast Ideas',
            'category': 'nutrition',
            'tags': 'fiber, breakfast',
            'excerpt': 'Quick morning bowls for steady energy.',
            'content': 'Start your morning with oats and chia seeds.\n\nPair with fresh berries.',
            'action': 'publish',
        })
        self.assertTrue(BlogPost.objects.filter(title='High Fiber Breakfast Ideas', status='published').exists())

        self.client.login(username='alex', password='user123')
        blog_res = self.client.get(reverse('blog:health_blog') + '?q=Fiber')
        self.assertContains(blog_res, 'High Fiber Breakfast Ideas')

        # Meal edit updates existing entry instead of creating duplicate
        meal = MealEntry.objects.filter(user__username='alex').first()
        count_before = MealEntry.objects.filter(user__username='alex').count()
        self.client.post(reverse('health:add_meal'), {
            'meal_id': str(meal.id),
            'type': 'Breakfast',
            'food': meal.food.name,
            'qty': '200 g',
            'calories': '450',
        })
        self.assertEqual(MealEntry.objects.filter(user__username='alex').count(), count_before)
        meal.refresh_from_db()
        self.assertEqual(round(meal.calories), 450)

    def test_websocket_chat_consumer(self):
        alex = User.objects.get(username='alex')
        conv = Conversation.objects.filter(user=alex).first()

        async def run_ws():
            comm = WebsocketCommunicator(application, f'/ws/chat/{conv.id}/')
            comm.scope['user'] = alex
            connected, _ = await comm.connect()
            self.assertTrue(connected)
            await comm.send_json_to({'message': 'Hello via WebSocket!'})
            response = await comm.receive_json_from()
            self.assertEqual(response['message'], 'Hello via WebSocket!')
            self.assertEqual(response['sender_id'], alex.id)
            await comm.disconnect()

        async_to_sync(run_ws)()
        self.assertTrue(ChatMessage.objects.filter(conversation=conv, content='Hello via WebSocket!').exists())

    def test_dietitian_domain_email_gets_dietitian_role(self):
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
        self.assertEqual(get_redirect_url_for_user(u), reverse('accounts:pending_approval'))
