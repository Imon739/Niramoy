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
from modules.accounts.models import ActivityLog
from modules.accounts.activity_logger import log_activity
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

    def test_registration_login_logout_and_account_profile_remain_active(self):
        registration = self.client.post(reverse('accounts:register'), {
            'name': 'Auth Test User',
            'email': 'auth.test@example.com',
            'password': 'StrongPass123',
            'password_confirm': 'StrongPass123',
            'role': 'User',
        })
        self.assertRedirects(registration, reverse('health:user_dashboard'))

        user = User.objects.get(email='auth.test@example.com')
        self.assertTrue(user.check_password('StrongPass123'))
        self.assertEqual(user.profile.role, 'user')

        logout_response = self.client.get(reverse('accounts:logout'))
        self.assertRedirects(logout_response, reverse('accounts:login'))
        login_response = self.client.post(reverse('accounts:login'), {
            'email': 'auth.test@example.com',
            'password': 'StrongPass123',
        })
        self.assertRedirects(login_response, reverse('health:user_dashboard'))

        profile_response = self.client.put(
            '/api/auth/me/',
            {'full_name': 'Updated Auth User'},
            content_type='application/json',
        )
        self.assertEqual(profile_response.status_code, 200)
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.full_name, 'Updated Auth User')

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

    def test_meal_tracking_write_is_temporarily_unavailable(self):
        self.client.login(username='alex', password='user123')
        meal_count = MealEntry.objects.filter(user__username='alex').count()
        response = self.client.post(reverse('health:add_meal'), {
            'type': 'Dinner',
            'food': 'Cheese burger & fries',
            'qty': '1 meal',
            'calories': '1500',
        })
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, 'This feature is temporarily unavailable.', status_code=503)
        self.assertEqual(MealEntry.objects.filter(user__username='alex').count(), meal_count)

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
        for path in ['/api/auth/me/', '/api/blog/published/', '/api/auth/activity-history/']:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, f"API failed on {path}")
        for path in [
            '/api/auth/health-profile/', '/api/dashboard/summary/', '/api/meals/',
            '/api/foods/', '/api/water/', '/api/sleep/', '/api/weight/',
            '/api/diet-plans/my-plan/', '/api/notifications/', '/api/reports/weekly/',
        ]:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 503, f"Expected frozen API for {path}")
            self.assertEqual(r.json().get('detail'), 'This feature is temporarily unavailable.')

    def test_account_management_apis_remain_admin_only(self):
        self.client.login(username='alex', password='user123')
        self.assertEqual(self.client.get('/api/auth/users/').status_code, 403)
        self.assertEqual(self.client.get('/api/auth/dietitians/').status_code, 403)

        self.client.login(username='sysadmin', password='admin123')
        self.assertEqual(self.client.get('/api/auth/users/').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/dietitians/').status_code, 200)

    def test_second_admin_email_and_blog_and_meal_edit(self):
        # 2nd admin email recognized from env
        adm2 = User.objects.filter(email='brainrot115599@gmail.com').first()
        self.assertIsNotNone(adm2)
        self.assertEqual(adm2.profile.role, 'admin')
        self.assertEqual(get_redirect_url_for_user(adm2), reverse('health:admin_dashboard'))

        # Blog writes are frozen, while published blog retrieval stays available.
        self.client.login(username='drmaya', password='diet123')
        blog_count = BlogPost.objects.count()
        blog_response = self.client.post(reverse('blog:blog_management'), {
            'title': 'High Fiber Breakfast Ideas',
            'category': 'nutrition',
            'tags': 'fiber, breakfast',
            'excerpt': 'Quick morning bowls for steady energy.',
            'content': 'Start your morning with oats and chia seeds.\n\nPair with fresh berries.',
            'action': 'publish',
        })
        self.assertEqual(blog_response.status_code, 503)
        self.assertEqual(BlogPost.objects.count(), blog_count)

        self.client.login(username='alex', password='user123')
        self.assertEqual(self.client.get('/api/blog/published/').status_code, 200)

        # Meal edit requests are rejected and do not alter existing records.
        meal = MealEntry.objects.filter(user__username='alex').first()
        count_before = MealEntry.objects.filter(user__username='alex').count()
        calories_before = meal.calories
        meal_response = self.client.post(reverse('health:add_meal'), {
            'meal_id': str(meal.id),
            'type': 'Breakfast',
            'food': meal.food.name,
            'qty': '200 g',
            'calories': '450',
        })
        self.assertEqual(meal_response.status_code, 503)
        self.assertEqual(MealEntry.objects.filter(user__username='alex').count(), count_before)
        meal.refresh_from_db()
        self.assertEqual(meal.calories, calories_before)

    def test_websocket_chat_consumer(self):
        alex = User.objects.get(username='alex')
        conv = Conversation.objects.filter(user=alex).first()

        async def run_ws():
            comm = WebsocketCommunicator(application, f'/ws/chat/{conv.id}/')
            comm.scope['user'] = alex
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4003)

        async_to_sync(run_ws)()
        self.assertFalse(ChatMessage.objects.filter(conversation=conv, content='Hello via WebSocket!').exists())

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


class ActivityTrackingTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='audit_user',
            email='audit@example.com',
            password='AuditPass123',
        )
        UserProfile.objects.create(user=self.user, role='user', full_name='Audit User')
        HealthProfile.objects.create(user=self.user)
        self.admin = User.objects.create_user(
            username='audit_admin',
            email='audit-admin@example.com',
            password='AuditPass123',
        )
        UserProfile.objects.create(user=self.admin, role='admin', full_name='Audit Admin')
        self.dietitian = User.objects.create_user(
            username='audit_dietitian',
            email='audit-dietitian@example.com',
            password='AuditPass123',
        )
        UserProfile.objects.create(
            user=self.dietitian,
            role='dietitian',
            full_name='Audit Dietitian',
        )

    def test_registration_login_logout_and_failed_login_are_logged(self):
        response = self.client.post(reverse('accounts:register'), {
            'name': 'New Audit User',
            'email': 'new.audit@example.com',
            'password': 'StrongPass123',
            'password_confirm': 'StrongPass123',
            'role': 'user',
        })
        self.assertEqual(response.status_code, 302)
        registered_user = User.objects.get(email='new.audit@example.com')

        registration = ActivityLog.objects.get(user=registered_user, action='REGISTER')
        self.assertEqual(registration.user_role, 'USER')
        self.assertEqual(registration.username, registered_user.username)
        self.assertEqual(registration.full_name, 'New Audit User')
        self.assertNotIn('StrongPass123', registration.description)
        self.assertTrue(ActivityLog.objects.filter(user=registered_user, action='LOGIN').exists())

        self.client.get(reverse('accounts:logout'))
        self.client.post(reverse('accounts:login'), {
            'email': registered_user.email,
            'password': 'StrongPass123',
        })
        self.assertTrue(ActivityLog.objects.filter(user=registered_user, action='LOGOUT').exists())
        self.assertEqual(ActivityLog.objects.filter(user=registered_user, action='LOGIN').count(), 2)

        self.client.get(reverse('accounts:logout'))
        self.client.post(reverse('accounts:login'), {
            'email': registered_user.email,
            'password': 'wrong-password',
        })
        failed_login = ActivityLog.objects.get(action='LOGIN_FAILED')
        self.assertIsNone(failed_login.user_id)
        self.assertEqual(failed_login.email, '')
        self.assertNotIn('wrong-password', failed_login.description)

    def test_history_is_self_scoped_and_system_audit_is_admin_only(self):
        log_activity(
            user=self.user,
            action='MEAL_CREATE',
            description='Logged a meal entry.',
            related_table='meal_entries',
            related_record_id=7,
        )
        log_activity(
            user=self.admin,
            action='USER_ACTIVATE',
            description='Changed a user account activation status.',
            related_table='auth_user',
            related_record_id=self.user.id,
        )

        self.client.force_login(self.user)
        own_history = self.client.get('/api/auth/activity-history/')
        self.assertEqual(own_history.status_code, 200)
        self.assertTrue(all(row['username'] == self.user.username for row in own_history.json()))
        self.assertEqual(self.client.get('/api/auth/admin/activity-history/').status_code, 403)

        self.client.force_login(self.dietitian)
        self.assertEqual(self.client.get('/api/auth/admin/activity-history/').status_code, 403)

        self.client.force_login(self.admin)
        admin_history = self.client.get(
            '/api/auth/admin/activity-history/?username=audit_admin&role=ADMIN&action=USER_ACTIVATE'
        )
        self.assertEqual(admin_history.status_code, 200)
        self.assertEqual(len(admin_history.json()['results']), 1)
        self.assertEqual(admin_history.json()['results'][0]['user_id'], self.admin.id)
        self.assertEqual(admin_history.json()['stats']['total_activities'], 5)

    @override_settings(FROZEN_FEATURES={'health_profile': False})
    def test_profile_and_health_profile_updates_are_logged_without_values(self):
        self.client.force_login(self.user)
        response = self.client.put(
            '/api/auth/me/',
            {'full_name': 'Updated Audit User'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ActivityLog.objects.filter(
            user=self.user, action='PROFILE_UPDATE', related_table='user_profiles'
        ).exists())

        response = self.client.put(
            '/api/auth/health-profile/',
            {'weight_kg': 74.2, 'allergies': 'private health value'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        activity = ActivityLog.objects.get(user=self.user, action='HEALTH_PROFILE_UPDATE')
        self.assertNotIn('74.2', activity.description)
        self.assertNotIn('private health value', activity.description)

    @override_settings(FROZEN_FEATURES={'health_tracking': False})
    def test_water_crud_actions_create_audit_entries(self):
        self.client.force_login(self.user)
        response = self.client.post(
            '/api/water/',
            {'amount_ml': 300, 'date': '2026-12-20'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        record_id = response.json()['id']

        response = self.client.put(
            f'/api/water/{record_id}/',
            {'amount_ml': 450, 'date': '2026-12-20'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.delete(f'/api/water/{record_id}/')
        self.assertEqual(response.status_code, 204)
        actions = list(ActivityLog.objects.filter(
            user=self.user,
            related_table='water_intakes',
            related_record_id=record_id,
        ).values_list('action', flat=True))
        self.assertEqual(set(actions), {
            'WATER_INTAKE_DELETE',
            'WATER_INTAKE_UPDATE',
            'WATER_INTAKE_CREATE',
        })
