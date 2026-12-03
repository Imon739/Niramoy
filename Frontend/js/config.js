/**
 * Central configuration for NIRAMOY standalone static frontend.
 */
const API_BASE_URL = 'https://niramoy-backend-ob7o.onrender.com';
const WS_BASE_URL = API_BASE_URL.replace(/^http/, 'ws');

const APP_ROUTES = {
  home: 'index.html',
  login: 'login.html',
  register: 'register.html',
  pendingApproval: 'pending-approval.html',
  userDashboard: 'dashboard.html',
  dietitianDashboard: 'dietitian-dashboard.html',
  adminDashboard: 'admin-dashboard.html',
  healthProfile: 'health-profile.html',
  mealTracking: 'meal-tracking.html',
  waterTracking: 'water-tracking.html',
  sleepTracking: 'sleep-tracking.html',
  weightTracking: 'weight-tracking.html',
  nutrition: 'nutrition.html',
  mealPlans: 'meal-plans.html',
  healthBlog: 'health-blog.html',
  blogDetail: 'blog-detail.html',
  blogManagement: 'blog-management.html',
  reports: 'reports.html',
  chat: 'chat.html',
  settings: 'settings.html',
  users: 'users.html',
  dietitians: 'dietitians.html',
  foodDatabase: 'food-database.html',
  dietitianProfileSettings: 'dietitian-profile-settings.html',
};

function resolveMediaUrl(path, fallback = 'images/health-blog-cover.jpg') {
  if (!path) return fallback;
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  return API_BASE_URL + (path.startsWith('/') ? path : '/' + path);
}

function mapBackendLink(link) {
  if (!link) return '';
  if (link.endsWith('.html')) return link;
  const clean = link.split('?')[0].replace(/\/+$/, '');
  const map = {
    '/dashboard/user': APP_ROUTES.userDashboard,
    '/dashboard/dietitian': APP_ROUTES.dietitianDashboard,
    '/dashboard/admin': APP_ROUTES.adminDashboard,
    '/dashboard/health-profile': APP_ROUTES.healthProfile,
    '/dashboard/meals': APP_ROUTES.mealTracking,
    '/dashboard/water': APP_ROUTES.waterTracking,
    '/dashboard/sleep': APP_ROUTES.sleepTracking,
    '/dashboard/weight': APP_ROUTES.weightTracking,
    '/dashboard/settings': APP_ROUTES.settings,
    '/nutrition': APP_ROUTES.nutrition,
    '/nutrition/manage': APP_ROUTES.mealPlans,
    '/blog': APP_ROUTES.healthBlog,
    '/blog/manage': APP_ROUTES.blogManagement,
    '/chat': APP_ROUTES.chat,
    '/chat/messages': APP_ROUTES.chat,
    '/reports': APP_ROUTES.reports,
    '/reports/admin': APP_ROUTES.reports,
  };
  return map[clean] || APP_ROUTES.userDashboard;
}
