from django.urls import path

from . import views
from .admin import admin_site

urlpatterns = [
    path('', views.index, name='home'),
    path('signin/', views.signin_view, name='signin'),
    path('authenticate/', views.signin, name='authenticate'),
    path('signup/', views.signup_view, name='signup'),
    path('create_user/', views.signup, name='create_user'),
    path('logout/', views.logout_view, name='logout'),
    path('figures/', views.figures_view, name='figures'),
    path('figures/details/id=<int:id>/', views.figure_detail, name='figure_detail'),
    path('search/', views.figures_view, name='figure_search'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:id>/', views.cart_update, name='cart_update'),
    path('purchase/', views.purchase_view, name='purchase'),
    path('create_order/', views.create_order, name='create_order'),
    path('orders/', views.orders_view, name='orders'),
    path('orders/details/id=<int:id>/', views.order_detail, name='order_detail'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/details/id=<int:id>/', views.notification_detail, name='notification_detail'),
    path('about/', views.about_view, name='about'),
    path('admin/statistics/', admin_site.admin_view(views.statistics_view), name='statistics'),
    path('admin/modes/', admin_site.admin_view(views.modes_view), name='modes'),
    path('admin/', admin_site.urls),
]
