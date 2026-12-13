"""Verification tests for temporary feature freezes and active core flows."""
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from config.asgi import application
from config.feature_flags import FEATURE_FROZEN_MESSAGE
from modules.accounts.models import DietitianProfile, UserProfile
from modules.blog.models import BlogPost
from modules.communication.models import ChatMessage, Conversation, Notification
from modules.health.models import Food, MealEntry, SleepRecord, WaterIntake, WeightRecord
from modules.nutrition.models import DietPlan


class FeatureFreezeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_niramoy')

    def setUp(self):
        self.client = Client()

    def test_messaging_frozen_apis_views_and_websocket(self):
        self.client.login(username='alex', password='user123')
        alex = User.objects.get(username='alex')
        drmaya = User.objects.get(username='drmaya')
        conv = Conversation.objects.filter(user=alex).first()
        conv_count_before = Conversation.objects.count()
        msg_count_before = ChatMessage.objects.count()
        notif_count_before = Notification.objects.count()

        # API endpoints reject all messaging operations
        for method, path, payload in [
            ('get', '/api/conversations/', None),
            ('post', '/api/conversations/', {'user': alex.id, 'dietitian': drmaya.id}),
            ('get', f'/api/conversations/{conv.id}/', None),
            ('delete', f'/api/conversations/{conv.id}/', None),
            ('get', '/api/chat/', None),
            ('post', '/api/chat/', {'conversation': conv.id, 'content': 'Bypass test'}),
        ]:
            res = getattr(self.client, method)(path, data=payload or {}, content_type='application/json')
            self.assertEqual(res.status_code, 503, f"Expected 503 for {method.upper()} {path}")
            self.assertEqual(res.json().get('detail'), FEATURE_FROZEN_MESSAGE)

        # Page remains visible, but ?with= and POST do not create records and show frozen message
        page_res = self.client.get(reverse('communication:chat'))
        self.assertEqual(page_res.status_code, 200)
        self.assertContains(page_res, 'Messages')

        with_res = self.client.get(f"{reverse('communication:chat')}?with={drmaya.id}", follow=True)
        self.assertContains(with_res, FEATURE_FROZEN_MESSAGE)

        post_res = self.client.post(
            reverse('communication:chat'),
            {'content': 'Should not be saved'},
            follow=True,
        )
        self.assertContains(post_res, FEATURE_FROZEN_MESSAGE)

        # WebSocket chat rejects connection
        async def check_ws():
            comm = WebsocketCommunicator(application, f'/ws/chat/{conv.id}/')
            comm.scope['user'] = alex
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4003)

        async_to_sync(check_ws)()

        self.assertEqual(Conversation.objects.count(), conv_count_before)
        self.assertEqual(ChatMessage.objects.count(), msg_count_before)
        self.assertEqual(Notification.objects.count(), notif_count_before)

    def test_blog_writing_frozen_while_published_blogs_remain_readable(self):
        self.client.login(username='drmaya', password='diet123')
        post = BlogPost.objects.filter(author__username='drmaya').first()
        blog_count_before = BlogPost.objects.count()

        # Management API blocks create/update/partial_update/destroy
        create_res = self.client.post('/api/blog/manage/', {
            'title': 'Blocked Post',
            'content': 'Blocked content',
            'status': 'published',
        }, content_type='application/json')
        self.assertEqual(create_res.status_code, 503)
        self.assertEqual(create_res.json().get('detail'), FEATURE_FROZEN_MESSAGE)

        patch_res = self.client.patch(f'/api/blog/manage/{post.id}/', {'title': 'Hacked'}, content_type='application/json')
        self.assertEqual(patch_res.status_code, 503)

        del_res = self.client.delete(f'/api/blog/manage/{post.id}/')
        self.assertEqual(del_res.status_code, 503)

        # Management HTML view renders 200, but POST actions are rejected
        get_res = self.client.get(reverse('blog:blog_management'))
        self.assertEqual(get_res.status_code, 200)
        self.assertContains(get_res, 'Create blog post')

        for payload in [
            {'title': 'New Post', 'content': 'Body', 'action': 'publish'},
            {'post_id': str(post.id), 'action': 'toggle_status'},
            {'post_id': str(post.id), 'action': 'delete'},
        ]:
            post_res = self.client.post(reverse('blog:blog_management'), payload, follow=True)
            self.assertContains(post_res, FEATURE_FROZEN_MESSAGE)

        self.assertEqual(BlogPost.objects.count(), blog_count_before)

        # Published blogs remain readable via web & API
        self.client.login(username='alex', password='user123')
        pub_api = self.client.get('/api/blog/published/')
        self.assertEqual(pub_api.status_code, 200)
        pub_page = self.client.get(reverse('blog:health_blog'))
        self.assertEqual(pub_page.status_code, 200)
        published_post = BlogPost.objects.filter(status='published').first()
        detail_page = self.client.get(reverse('blog:blog_detail', args=[published_post.slug]))
        self.assertEqual(detail_page.status_code, 200)
        self.assertContains(detail_page, published_post.title)

    def test_notifications_frozen_and_meal_plan_creation_still_works(self):
        self.client.login(username='alex', password='user123')
        alex = User.objects.get(username='alex')
        notif = Notification.objects.filter(user=alex).first()
        notif_count_before = Notification.objects.count()

        for method, path in [
            ('get', '/api/notifications/'),
            ('post', '/api/notifications/'),
            ('post', f'/api/notifications/{notif.id}/mark_read/'),
            ('post', '/api/notifications/mark_all_read/'),
        ]:
            res = getattr(self.client, method)(path, content_type='application/json')
            self.assertEqual(res.status_code, 503, f"Expected 503 for {method.upper()} {path}")
            self.assertEqual(res.json().get('detail'), FEATURE_FROZEN_MESSAGE)

        async def check_notif_ws():
            comm = WebsocketCommunicator(application, '/ws/notifications/')
            comm.scope['user'] = alex
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4003)

        async_to_sync(check_notif_ws)()

        # Dietitian assigning a meal plan MUST still work without creating a notification
        self.client.login(username='drmaya', password='diet123')
        plans_before = DietPlan.objects.count()
        plan_res = self.client.post(reverse('nutrition:meal_plans'), {
            'title': 'Active Core Plan',
            'assigned_to': str(alex.id),
            'start_date': '2026-12-14',
            'end_date': '2026-12-21',
            'daily_calorie_target': '2100',
            'Breakfast-food': 'Oatmeal',
            'Breakfast-qty': '1 bowl',
            'Breakfast-calories': '350',
            'notes': 'Keep hydrated',
            'action': 'assign',
        })
        self.assertEqual(plan_res.status_code, 302)
        self.assertEqual(DietPlan.objects.count(), plans_before + 1)
        self.assertEqual(Notification.objects.count(), notif_count_before)

    def test_advanced_search_filtering_frozen_while_basic_retrieval_works(self):
        self.client.login(username='alex', password='user123')

        # Basic retrieval without search/filter params works
        for path in [
            '/api/foods/',
            '/api/meals/',
            '/api/water/',
            '/api/sleep/',
            '/api/weight/',
            '/api/blog/published/',
            '/api/auth/activity-history/',
        ]:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Basic retrieval failed for {path}")

        # Direct API requests with search/filter/ordering params are rejected
        for path in [
            '/api/foods/?search=oat',
            '/api/foods/?category=fruit',
            '/api/foods/?ordering=calories_per_100g',
            '/api/meals/?meal_type=breakfast',
            '/api/blog/published/?search=nutrition',
            '/api/blog/published/?category=nutrition',
            '/api/auth/activity-history/?filter=last_7_days',
        ]:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 503, f"Expected 503 for {path}")
            self.assertEqual(res.json().get('detail'), FEATURE_FROZEN_MESSAGE)

        # Template search/filter shows freeze message and returns unfiltered page
        blog_search = self.client.get(f"{reverse('blog:health_blog')}?q=nonexistent_xyz")
        self.assertEqual(blog_search.status_code, 200)
        self.assertContains(blog_search, FEATURE_FROZEN_MESSAGE)
        self.assertGreaterEqual(len(blog_search.context['posts']), 1)

        self.client.login(username='sysadmin', password='admin123')
        food_search = self.client.get(f"{reverse('health:food_database')}?q=nonexistent_xyz")
        self.assertEqual(food_search.status_code, 200)
        self.assertContains(food_search, FEATURE_FROZEN_MESSAGE)
        self.assertGreaterEqual(food_search.context['foods'].count(), 1)

    def test_exports_frozen_while_reports_and_charts_work(self):
        self.client.login(username='alex', password='user123')

        # Normal report endpoints and pages work
        self.assertEqual(self.client.get('/api/reports/weekly/').status_code, 200)
        self.assertEqual(self.client.get('/api/reports/monthly/').status_code, 200)
        self.assertEqual(self.client.get(reverse('reports:reports')).status_code, 200)

        # Export attempts are rejected
        for path in [
            '/api/reports/weekly/?export=pdf',
            '/api/reports/monthly/?export=xlsx',
            '/api/reports/weekly/?download=csv',
        ]:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 503, f"Expected 503 for {path}")
            self.assertEqual(res.json().get('detail'), FEATURE_FROZEN_MESSAGE)

        rep_export = self.client.get(f"{reverse('reports:reports')}?export=pdf")
        self.assertEqual(rep_export.status_code, 200)
        self.assertContains(rep_export, FEATURE_FROZEN_MESSAGE)

    def test_core_user_dietitian_admin_flows_remain_active(self):
        # User health tracking + meal plan viewing + auth
        self.client.login(username='alex', password='user123')
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 200)
        self.assertEqual(self.client.get('/api/dashboard/summary/').status_code, 200)
        self.assertEqual(self.client.get('/api/diet-plans/my-plan/').status_code, 200)

        water_before = WaterIntake.objects.count()
        self.assertEqual(self.client.post(reverse('health:water_tracking'), {'amount_ml': '250'}).status_code, 302)
        self.assertEqual(WaterIntake.objects.count(), water_before + 1)

        sleep_before = SleepRecord.objects.count()
        self.assertEqual(self.client.post(reverse('health:sleep_tracking'), {'duration_hours': '8', 'quality': 'good'}).status_code, 302)
        self.assertEqual(SleepRecord.objects.count(), sleep_before + 1)

        weight_before = WeightRecord.objects.count()
        self.assertEqual(self.client.post(reverse('health:weight_tracking'), {'weight_kg': '71.5'}).status_code, 302)
        self.assertEqual(WeightRecord.objects.count(), weight_before + 1)

        meals_before = MealEntry.objects.count()
        self.assertEqual(self.client.post(reverse('health:add_meal'), {
            'type': 'Breakfast', 'food': 'Oatmeal', 'qty': '150 g', 'calories': '300',
        }).status_code, 302)
        self.assertEqual(MealEntry.objects.count(), meals_before + 1)

        # Admin food management & dietitian approval
        self.client.login(username='sysadmin', password='admin123')
        self.assertEqual(self.client.get(reverse('health:admin_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('accounts:admin_users')).status_code, 200)
        self.assertEqual(self.client.get(reverse('accounts:admin_dietitians')).status_code, 200)
        foods_before = Food.objects.count()
        self.assertEqual(self.client.post(reverse('health:food_database'), {
            'name': 'Test Quinoa', 'category': 'grain', 'calories': '120',
            'protein': '4.4', 'carbs': '21.3', 'fat': '1.9', 'fiber': '2.8',
        }).status_code, 302)
        self.assertEqual(Food.objects.count(), foods_before + 1)

        # Unverified dietitian approval works
        pending_user = User.objects.create_user(username='newdiet', email='newdiet@example.com', password='password123')
        UserProfile.objects.create(user=pending_user, role='dietitian', full_name='New Dietitian')
        dp = DietitianProfile.objects.create(user=pending_user, is_verified=False)
        self.assertEqual(self.client.post(reverse('accounts:admin_dietitian_action', args=[dp.id, 'approve'])).status_code, 302)
        dp.refresh_from_db()
        self.assertTrue(dp.is_verified)

    @override_settings(FROZEN_FEATURES={
        'messaging': False,
        'blog_writing': False,
        'blog_engagement': False,
        'realtime_notifications': False,
        'advanced_search_filtering': False,
        'export_reports': False,
    })
    def test_unfreezing_flags_restores_features(self):
        self.client.login(username='alex', password='user123')
        self.assertEqual(self.client.get('/api/notifications/').status_code, 200)
        self.assertEqual(self.client.get('/api/conversations/').status_code, 200)
        self.assertEqual(self.client.get('/api/blog/published/?category=nutrition').status_code, 200)
        self.client.login(username='drmaya', password='diet123')
        res = self.client.post('/api/blog/manage/', {
            'title': 'Re-enabled Blog',
            'content': 'Works again!',
            'status': 'published',
        }, content_type='application/json')
        self.assertEqual(res.status_code, 201)
