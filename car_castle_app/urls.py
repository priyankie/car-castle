# urls.py
from django.urls import path
from django.views.generic import RedirectView
from . import views


urlpatterns = [
    # Basic pages
    path('', views.index, name='index'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('terms/', views.terms, name='terms'),
    path('fleet/', views.fleet, name='fleet'),
    path('account/', views.account, name='account'),
    path('header/', views.header, name='header'),
    path('car/<int:car_id>/', views.car_detail, name='car_detail'),
    path('payment-calculate/', views.payment_calculate, name='payment_calculate'),
    path('process-payment/', views.process_payment, name='process_payment'),
    path('reset/', views.reset_view, name='reset'),
    
    # Authentication
    path('signin/', views.signin, name='signin'),
    path('signup/', views.signup_view, name='signup'),
    path('signin/submit/', views.signin_view, name='signin_view'),
    path('logout/', views.logout_view, name='logout'),
    
    # Profile & Dashboard
    path('welcome/', views.welcome_view, name='welcome'),
    path('profile/', views.profile_view, name='profile'),
    path('edit-profile/', views.edit_profile, name='edit_profile'),
    path('update-profile/', views.update_profile, name='update_profile'),
    path('update-password/', views.update_password, name='update_password'),
    path('booking-history/', views.booking_history_view, name='booking_history'),
    
    # Booking & Payment
    path('book/<int:car_id>/', views.book_car, name='book_car'),
    path('calculate-booking/<int:car_id>/', views.calculate_booking, name='calculate_booking'),
    path('submit-feedback/<int:car_id>/', views.submit_feedback, name='submit_feedback'),
    

    
    # Redirect Django's default login
    path('accounts/login/', RedirectView.as_view(pattern_name='signin', permanent=False)),

    path('admin/bookings/', views.admin_customer_bookings, name='admin_bookings'),
    path('admin/bookings/<int:customer_id>/', views.admin_customer_bookings, name='customer_bookings'),
    # In urls.py, add this path:
    path('booking-success/', views.booking_success, name='booking_success'),



    # ------------------REPORTS============================# At the bottom of car_castle_app/urls.py
path('reports/', views.report_dashboard, name='report_dashboard'),
path('reports/bookings/', views.report_bookings, name='report_bookings'),
path('reports/revenue/', views.report_revenue, name='report_revenue'),


# ===============CANCEL===================
path('cancel-booking/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),


]