from datetime import datetime, timedelta, date
import pytz
from django.db import models
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Customer, Car, Category, Booking, Payment, Feedback
from decimal import Decimal
from django.urls import reverse
import uuid
from django.http import JsonResponse
from django.db.models import Max

# --------------------------------------------------------------------------
import paypalrestsdk
from django.conf import settings

# Configure PayPal once at the top
paypalrestsdk.configure({
    "mode": settings.PAYPAL_MODE,
    "client_id": settings.PAYPAL_CLIENT_ID,
    "client_secret": settings.PAYPAL_CLIENT_SECRET
})
# ------------------------------------------------------------------------------
def index(request):
    return render(request, 'index.html')

def contact(request):
    return render(request, 'contact.html')

def about(request):
    return render(request, 'about-us.html')

def terms(request):
    return render(request, 'terms.html')

def fleet(request):
    # Get category filter from URL
    category_id = request.GET.get('category')
    
    # Start with all available cars
    cars = Car.objects.filter(available=True)
    
    # Apply category filter if provided
    if category_id:
        try:
            category = Category.objects.get(id=category_id)
            cars = cars.filter(category=category)
            current_category = category
        except (Category.DoesNotExist, ValueError):
            current_category = None
    else:
        current_category = None
    
    # Get all categories
    categories = Category.objects.all()
    
    context = {
        'cars': cars,
        'categories': categories,
        'current_category': current_category,
        'page_title': 'Our Fleet | Car Castle'
    }
    return render(request, 'fleet.html', context)

def account(request):
    return render(request, 'account.html')

def header(request):
    return render(request, 'header.html')

def car_detail(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    
    # Get feedback for this car
    feedbacks = Feedback.objects.filter(car=car).order_by('-created_at')[:10]
    
    # Calculate average rating
    avg_rating = feedbacks.aggregate(models.Avg('rating'))['rating__avg'] or 0
    
    context = {
        'car': car, 
        'now': timezone.now(),
        'feedbacks': feedbacks,
        'average_rating': avg_rating,
        'feedback_count': feedbacks.count(),
    }
    return render(request, 'car_detail.html', context)

def signin(request):
    return render(request, 'auth/signin.html')

def payment_view(request):
    return render(request, 'payment.html')

def reset_view(request):
    return render(request, 'auth/reset.html')

def signin_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            # Try to authenticate with Django's User system
            user = authenticate(request, username=email, password=password)
            
            if user is not None:
                # Login successful with Django User
                login(request, user)
                messages.success(request, f'Welcome back! You have successfully signed in.')
                
                # Check if there's a next parameter in URL
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('index')
            else:
                messages.error(request, 'Invalid email or password!')
                    
        except Exception as e:
            messages.error(request, f'Login error: {str(e)}')
    
    return render(request, 'auth/signin.html')

@login_required
def welcome_view(request):
    try:
        customer = Customer.objects.get(email=request.user.email)
        
        # Get all bookings for this customer
        bookings = Booking.objects.filter(customer=customer).select_related('car').order_by('-pickup_date')
        
        # Convert to list to avoid lazy evaluation issues
        bookings_list = list(bookings)
        
        # Count bookings
        total_bookings = len(bookings_list)
        
        # Get upcoming bookings
        now = datetime.now()
        upcoming_bookings = [b for b in bookings_list if b.pickup_date.replace(tzinfo=None) > now]
        
        # Calculate days as member
        member_days = (datetime.now().date() - customer.created_at.date()).days
        
        context = {
            'customer': customer,
            'bookings': bookings_list,
            'total_bookings': total_bookings,
            'upcoming_count': len(upcoming_bookings),
            'member_days': member_days,
        }
        
        return render(request, 'auth/welcome.html', context)
        
    except Customer.DoesNotExist:
        messages.error(request, 'Customer profile not found!')
        return redirect('signin')
    except Exception as e:
        print(f"Error in welcome_view: {e}")
        context = {
            'customer': None,
            'bookings': [],
            'total_bookings': 0,
            'upcoming_count': 0,
            'member_days': 0,
        }
        return render(request, 'auth/welcome.html', context)


# --------------------------------

# ----------------------------------------------------------------
def signup_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        contact_no = request.POST.get('contact_no')
        dob_str = request.POST.get('dob')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        # Store form data for repopulating
        form_data = {
            'name': name,
            'email': email,
            'contact_no': contact_no,
            'dob': dob_str,
        }
        
        # Check if passwords match
        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        # Check contact number
        if not contact_no:
            messages.error(request, 'Contact number is required!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        # Remove all non-digit characters
        contact_no_digits = ''.join(filter(str.isdigit, contact_no))
        
        if len(contact_no_digits) != 10:
            messages.error(request, 'Please enter a valid 10-digit contact number!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        clean_contact = contact_no_digits
        
        # Check if email already exists
        if Customer.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        # Check if contact number already exists
        if Customer.objects.filter(contact_no=clean_contact).exists():
            messages.error(request, 'Contact number already registered!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        # Check age (must be at least 18)
        try:
            dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            age = (date.today() - dob).days // 365
            if age < 18:
                messages.error(request, 'You must be at least 18 years old to register!')
                return render(request, 'auth/signup.html', {'form_data': form_data})
        except:
            messages.error(request, 'Invalid date of birth!')
            return render(request, 'auth/signup.html', {'form_data': form_data})
        
        try:
            # Create Django User
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password
            )
            
            # Create Customer
            customer = Customer(
                user=user,
                name=name,
                email=email,
                contact_no=clean_contact,
                dob=dob,
            )
            
            # Handle profile picture
            if 'profile_picture' in request.FILES and request.FILES['profile_picture']:
                customer.profile_picture = request.FILES['profile_picture']
            
            # Handle license photo
            if 'license_photo' in request.FILES and request.FILES['license_photo']:
                customer.license_photo = request.FILES['license_photo']
            
            # Save customer
            customer.save()
            
            messages.success(request, 'Account created successfully! Please sign in.')
            return redirect('signin')
            
        except Exception as e:
            messages.error(request, f'Error creating account: {str(e)}')
            return render(request, 'auth/signup.html', {'form_data': form_data})
    
    # GET request - show empty form
    return render(request, 'auth/signup.html')

def booking_history_view(request):
    return render(request, 'auth/booking-history.html')

@login_required
def profile_view(request):
    try:
        customer = Customer.objects.get(email=request.user.email)
        return render(request, 'profile.html', {'customer': customer})
    except Customer.DoesNotExist:
        messages.error(request, 'Customer profile not found!')
        return redirect('signin')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('index')

@login_required
def edit_profile(request):
    try:
        # Get customer by user (more reliable)
        customer = Customer.objects.get(user=request.user)
        return render(request, 'edit_profile.html', {'customer': customer})
    except Customer.DoesNotExist:
        messages.error(request, 'Customer profile not found!')
        return redirect('signin')

@login_required
def update_profile(request):
    if request.method == 'POST':
        try:
            # Get customer by user
            customer = Customer.objects.get(user=request.user)
            
            contact_no = request.POST.get('contact_no', '')
            
            # Validate contact number
            if contact_no:
                # Extract digits only
                contact_digits = ''.join(filter(str.isdigit, contact_no))
                if len(contact_digits) != 10:
                    messages.error(request, 'Please enter a valid 10-digit contact number!')
                    return redirect('edit_profile')
                customer.contact_no = contact_digits
            
            # Update other fields
            customer.name = request.POST.get('name', customer.name)
            
            # Check if email is being changed
            new_email = request.POST.get('email', customer.email)
            if new_email != customer.email:
                # Check if new email already exists
                if Customer.objects.filter(email=new_email).exclude(id=customer.id).exists():
                    messages.error(request, 'Email already exists!')
                    return redirect('edit_profile')
                customer.email = new_email
                request.user.email = new_email
                request.user.username = new_email
                request.user.save()
            
            # Update date of birth
            dob_str = request.POST.get('dob')
            if dob_str:
                try:
                    customer.dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
                except:
                    messages.error(request, 'Invalid date format!')
                    return redirect('edit_profile')
            
            # Handle profile picture upload
            if 'profile_picture' in request.FILES:
                profile_file = request.FILES['profile_picture']
                # Validate file size (max 5MB)
                if profile_file.size > 5 * 1024 * 1024:
                    messages.error(request, 'Profile picture too large (max 5MB)!')
                    return redirect('edit_profile')
                # Validate file type
                if not profile_file.name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    messages.error(request, 'Invalid image format! Use JPG, PNG or GIF.')
                    return redirect('edit_profile')
                customer.profile_picture = profile_file
            
            # Handle license photo upload
            if 'license_photo' in request.FILES:
                license_file = request.FILES['license_photo']
                # Validate file size (max 10MB)
                if license_file.size > 10 * 1024 * 1024:
                    messages.error(request, 'License photo too large (max 10MB)!')
                    return redirect('edit_profile')
                customer.license_photo = license_file
            
            # Save customer
            customer.save()
            
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
            
        except Customer.DoesNotExist:
            messages.error(request, 'Customer not found!')
        except Exception as e:
            messages.error(request, f'Error updating profile: {str(e)}')
    
    return redirect('edit_profile')

@login_required
def update_password(request):
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        try:
            # Check if user exists
            user = request.user
            
            # Verify current password using Django's authentication
            if not user.check_password(current_password):
                messages.error(request, 'Current password is incorrect!')
                return redirect('welcome')
            
            # Validate new password
            if len(new_password) < 8:
                messages.error(request, 'Password must be at least 8 characters long!')
                return redirect('welcome')
            
            if not any(char.isupper() for char in new_password):
                messages.error(request, 'Password must contain at least one uppercase letter!')
                return redirect('welcome')
            
            if not any(char.islower() for char in new_password):
                messages.error(request, 'Password must contain at least one lowercase letter!')
                return redirect('welcome')
            
            if not any(char.isdigit() for char in new_password):
                messages.error(request, 'Password must contain at least one number!')
                return redirect('welcome')
            
            if not any(char in '!@#$%^&*()_+-=[]{}|;:,.<>?`~' for char in new_password):
                messages.error(request, 'Password must contain at least one special character!')
                return redirect('welcome')
            
            if new_password != confirm_password:
                messages.error(request, 'New passwords do not match!')
                return redirect('welcome')
            
            # Check if new password is same as old
            if user.check_password(new_password):
                messages.error(request, 'New password cannot be same as old password!')
                return redirect('welcome')
            
            # Update password
            user.set_password(new_password)
            user.save()
            
            # Re-login the user
            login(request, user)
            
            messages.success(request, 'Password updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating password: {str(e)}')
    
    return redirect('welcome')

# ========== PAYMENT FLOW VIEWS - ALL PROTECTED WITH @login_required ==========

@login_required
def calculate_booking(request, car_id):
    """Calculate booking price and redirect to payment page"""
    # Only allow POST requests
    if request.method != 'POST':
        return redirect('car_detail', car_id=car_id)
    
    try:
        car = Car.objects.get(id=car_id)
        
        # Get form data
        pickup_date_str = request.POST.get('pickup_date')
        return_date_str = request.POST.get('return_date')
        pickup_location = request.POST.get('pickup_location', 'Car Castle Main Branch')
        dropoff_location = request.POST.get('dropoff_location', 'Car Castle Main Branch')
        
        # Validate dates
        if not pickup_date_str or not return_date_str:
            messages.error(request, 'Please select both pickup and return dates!')
            return redirect('car_detail', car_id=car_id)
        
        # Convert strings to datetime
        pickup_date = datetime.strptime(pickup_date_str, '%Y-%m-%dT%H:%M')
        return_date = datetime.strptime(return_date_str, '%Y-%m-%dT%H:%M')
        
        # Make timezone-aware (Asia/Kolkata)
        tz = pytz.timezone('Asia/Kolkata')
        pickup_date = tz.localize(pickup_date)
        return_date = tz.localize(return_date)
        
        # Validate dates
        current_time = datetime.now(tz)
        if pickup_date < current_time:
            messages.error(request, 'Pickup date cannot be in the past!')
            return redirect('car_detail', car_id=car_id)
        
        if return_date <= pickup_date:
            messages.error(request, 'Return date must be after pickup date!')
            return redirect('car_detail', car_id=car_id)
        
        # Check if car is available
        if not car.available:
            messages.error(request, 'This car is no longer available for booking!')
            return redirect('car_detail', car_id=car_id)
        
        # Calculate hours
        duration = return_date - pickup_date
        total_hours = int(duration.total_seconds() / 3600)
        
        if total_hours < 1:
            messages.error(request, 'Minimum booking duration is 1 hour!')
            return redirect('car_detail', car_id=car_id)
        
        # Calculate prices
        base_price = total_hours * car.rent_per_hour
        insurance = base_price * Decimal('0.05')
        tax = base_price * Decimal('0.18')
        total_amount = base_price + insurance + tax
        
        # Format dates for display
        formatted_pickup = pickup_date.strftime('%B %d, %Y at %I:%M %p')
        formatted_return = return_date.strftime('%B %d, %Y at %I:%M %p')
        duration_str = f"{total_hours} hour{'s' if total_hours > 1 else ''}"
        
        # Store in session for payment page
        request.session['booking_data'] = {
            'car_id': car.id,
            'car_name': car.name,
            'car_number': car.car_number,
            'car_type': car.car_type,
            'car_photo': car.photo.url if car.photo else '',
            'rent_per_hour': float(car.rent_per_hour),
            'pickup_date': pickup_date_str,
            'return_date': return_date_str,
            'pickup_date_display': formatted_pickup,
            'return_date_display': formatted_return,
            'pickup_location': pickup_location,
            'dropoff_location': dropoff_location,
            'total_hours': total_hours,
            'duration': duration_str,
            'base_price': float(base_price),
            'insurance': float(insurance),
            'tax': float(tax),
            'total_amount': float(total_amount),
        }
        
        # Redirect to payment page
        return redirect('payment_calculate')
        
    except Exception as e:
        messages.error(request, f'Error calculating booking: {str(e)}')
        return redirect('car_detail', car_id=car_id)

# @login_required
# def payment_calculate(request):
#     """Show payment page with calculated amount"""
#     booking_data = request.session.get('booking_data')
    
#     if not booking_data:
#         messages.error(request, 'No booking data found. Please select a car and booking dates first.')
#         return redirect('fleet')
    
#     try:
#         # Check if car still exists and is available
#         try:
#             car = Car.objects.get(id=booking_data['car_id'])
#             if not car.available:
#                 messages.error(request, 'Sorry, this car is no longer available for booking.')
#                 if 'booking_data' in request.session:
#                     del request.session['booking_data']
#                 return redirect('fleet')
#         except Car.DoesNotExist:
#             messages.error(request, 'Car not found.')
#             if 'booking_data' in request.session:
#                 del request.session['booking_data']
#             return redirect('fleet')
        
#         context = {
#             'car': car,
#             'booking_data': booking_data,
#             'pickup_date': booking_data['pickup_date_display'],
#             'return_date': booking_data['return_date_display'],
#             'pickup_location': booking_data['pickup_location'],
#             'dropoff_location': booking_data['dropoff_location'],
#             'hours': booking_data['total_hours'],
#             'duration': booking_data['duration'],
#             'base_price': round(booking_data['base_price'], 2),
#             'insurance': round(booking_data['insurance'], 2),
#             'tax': round(booking_data['tax'], 2),
#             'total': round(booking_data['total_amount'], 2),
#         }
        
#         return render(request, 'payment.html', context)
        
#     except Exception as e:
#         messages.error(request, f'Error loading payment: {str(e)}')
#         return redirect('fleet')

@login_required
def payment_calculate(request):
    """Show payment page with calculated amount"""
    booking_data = request.session.get('booking_data')
    
    if not booking_data:
        messages.error(request, 'No booking data found. Please select a car and booking dates first.')
        return redirect('fleet')
    
    try:
        # Check if car still exists and is available
        try:
            car = Car.objects.get(id=booking_data['car_id'])
            if not car.available:
                messages.error(request, 'Sorry, this car is no longer available for booking.')
                if 'booking_data' in request.session:
                    del request.session['booking_data']
                return redirect('fleet')
        except Car.DoesNotExist:
            messages.error(request, 'Car not found.')
            if 'booking_data' in request.session:
                del request.session['booking_data']
            return redirect('fleet')
        
        # Calculate USD amount for PayPal (approximate)
        exchange_rate = 83  # 1 USD = 83 INR (approximate)
        total_usd = round(booking_data['total_amount'] / exchange_rate, 2)
        
        context = {
            'car': car,
            'booking_data': booking_data,
            'pickup_date': booking_data['pickup_date_display'],
            'return_date': booking_data['return_date_display'],
            'pickup_location': booking_data['pickup_location'],
            'dropoff_location': booking_data['dropoff_location'],
            'hours': booking_data['total_hours'],
            'duration': booking_data['duration'],
            'base_price': round(booking_data['base_price'], 2),
            'insurance': round(booking_data['insurance'], 2),
            'tax': round(booking_data['tax'], 2),
            'total': round(booking_data['total_amount'], 2),
            'total_usd': total_usd,  # Add this for PayPal
        }
        
        return render(request, 'payment.html', context)
        
    except Exception as e:
        messages.error(request, f'Error loading payment: {str(e)}')
        return redirect('fleet')

# @login_required
# def process_payment(request):
#     """Process payment and create booking"""
#     if request.method == 'POST':
#         try:
#             booking_data = request.session.get('booking_data')
            
#             if not booking_data:
#                 messages.error(request, 'Session expired. Please start over.')
#                 return redirect('fleet')
            
#             car = Car.objects.get(id=booking_data['car_id'])
#             customer = Customer.objects.get(user=request.user)
            
#             # Double-check car availability
#             if not car.available:
#                 messages.error(request, 'Sorry, this car was just booked by someone else.')
#                 if 'booking_data' in request.session:
#                     del request.session['booking_data']
#                 return redirect('fleet')
            
#             # Get payment method
#             payment_method = request.POST.get('payment_method', 'Cash')
            
#             # Convert dates
#             pickup_date = datetime.strptime(booking_data['pickup_date'], '%Y-%m-%dT%H:%M')
#             return_date = datetime.strptime(booking_data['return_date'], '%Y-%m-%dT%H:%M')
#             tz = pytz.timezone('Asia/Kolkata')
#             pickup_date = tz.localize(pickup_date)
#             return_date = tz.localize(return_date)
            
#             # Create booking
#             booking = Booking.objects.create(
#                 customer=customer,
#                 car=car,
#                 pickup_date=pickup_date,
#                 return_date=return_date,
#                 pickup_location=booking_data['pickup_location'],
#                 dropoff_location=booking_data['dropoff_location'],
#                 total_hours=booking_data['total_hours'],
#                 total_price=booking_data['total_amount'],
#                 status='upcoming'
#             )
            
#             # Generate transaction ID for card payments
#             transaction_id = None
#             if payment_method in ['Credit Card', 'Debit Card']:
#                 import uuid
#                 transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
            
#             # Create payment
#             payment = Payment.objects.create(
#                 booking=booking,
#                 amount=booking_data['total_amount'],
#                 payment_method=payment_method,
#                 payment_status='Completed',
#                 transaction_id=transaction_id
#             )
            
#             # Mark car as unavailable
#             car.available = False
#             car.save()
            
#             # Clear session data
#             if 'booking_data' in request.session:
#                 del request.session['booking_data']
            
#             # Store booking reference for success page
#             request.session['last_booking_reference'] = booking.booking_reference
            
#             messages.success(request, f'Booking successful! Booking ID: {booking.booking_reference}')
#             return redirect('booking_success')
            
#         except Customer.DoesNotExist:
#             messages.error(request, 'Please complete your profile before making a payment.')
#             return redirect('edit_profile')
#         except Exception as e:
#             messages.error(request, f'Error processing payment: {str(e)}')
#             return redirect('payment_calculate')
    
#     return redirect('payment_calculate')

@login_required
def process_payment(request):
    """Process payment and create booking"""
    if request.method == 'POST':
        try:
            booking_data = request.session.get('booking_data')
            
            if not booking_data:
                # Check if it's an AJAX request with JSON data
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Session expired. Please start over.'
                    }, status=400)
                messages.error(request, 'Session expired. Please start over.')
                return redirect('fleet')
            
            car = Car.objects.get(id=booking_data['car_id'])
            customer = Customer.objects.get(user=request.user)
            
            # Double-check car availability
            if not car.available:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Sorry, this car was just booked by someone else.'
                    }, status=400)
                messages.error(request, 'Sorry, this car was just booked by someone else.')
                if 'booking_data' in request.session:
                    del request.session['booking_data']
                return redirect('fleet')
            
            # Get payment method - Check both POST and AJAX data
            payment_method = request.POST.get('payment_method', 'PayPal')
            
            # Get PayPal specific data (from AJAX)
            paypal_order_id = request.POST.get('paypal_order_id')
            paypal_payer_email = request.POST.get('paypal_payer_email')
            amount_usd = request.POST.get('amount_usd')
            amount_inr = request.POST.get('amount_inr')
            
            # Convert dates
            pickup_date = datetime.strptime(booking_data['pickup_date'], '%Y-%m-%dT%H:%M')
            return_date = datetime.strptime(booking_data['return_date'], '%Y-%m-%dT%H:%M')
            tz = pytz.timezone('Asia/Kolkata')
            pickup_date = tz.localize(pickup_date)
            return_date = tz.localize(return_date)
            
            # Create booking
            booking = Booking.objects.create(
                customer=customer,
                car=car,
                pickup_date=pickup_date,
                return_date=return_date,
                pickup_location=booking_data['pickup_location'],
                dropoff_location=booking_data.get('dropoff_location', booking_data['pickup_location']),
                total_hours=booking_data['total_hours'],
                total_price=booking_data['total_amount'],
                status='upcoming'
            )
            
            # Create payment with PayPal details if available
            payment = Payment.objects.create(
                booking=booking,
                amount=booking_data['total_amount'],
                payment_method=payment_method,
                payment_status='Completed',
                transaction_id=paypal_order_id or f"TXN-{uuid.uuid4().hex[:10].upper()}"
            )
            
            # If PayPal payment, store additional info if you have a field for it
            # You might want to add a field to Payment model for paypal_email if needed
            # payment.paypal_email = paypal_payer_email
            # payment.save()
            
            # Mark car as unavailable
            car.available = False
            car.save()
            
            # Clear session data
            if 'booking_data' in request.session:
                del request.session['booking_data']
            
            # Store booking reference for success page
            request.session['last_booking_reference'] = booking.booking_reference
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'success',
                    'booking_id': booking.id,
                    'booking_reference': booking.booking_reference,
                    'message': 'Payment successful! Booking created.'
                })
            else:
                messages.success(request, f'Booking successful! Booking ID: {booking.booking_reference}')
                return redirect('booking_success')
            
        except Customer.DoesNotExist:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'error',
                    'message': 'Please complete your profile before making a payment.'
                }, status=400)
            messages.error(request, 'Please complete your profile before making a payment.')
            return redirect('edit_profile')
            
        except Car.DoesNotExist:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'error',
                    'message': 'Car not found.'
                }, status=400)
            messages.error(request, 'Car not found.')
            return redirect('fleet')
            
        except Exception as e:
            # Log the error
            import traceback
            traceback.print_exc()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'error',
                    'message': f'Error processing payment: {str(e)}'
                }, status=500)
            else:
                messages.error(request, f'Error processing payment: {str(e)}')
                return redirect('payment_calculate')
    
    return redirect('payment_calculate')

@login_required
def booking_success(request):
    """Show booking success page"""
    booking_reference = request.session.get('last_booking_reference')
    
    if not booking_reference:
        messages.error(request, 'No booking information found.')
        return redirect('welcome')
    
    try:
        booking = Booking.objects.get(booking_reference=booking_reference)
        
        # Clear the session data
        if 'last_booking_reference' in request.session:
            del request.session['last_booking_reference']
        
        context = {
            'booking': booking,
        }
        return render(request, 'booking_success.html', context)
        
    except Booking.DoesNotExist:
        messages.error(request, 'Booking not found.')
        return redirect('welcome')

def submit_feedback(request, car_id):
    """Submit feedback for a car"""
    # Check if user is logged in
    if not request.user.is_authenticated:
        messages.info(request, 'Please sign in to submit feedback.')
        return redirect(f'{reverse("signin")}?next={reverse("car_detail", args=[car_id])}')
    
    if request.method == 'POST':
        try:
            car = Car.objects.get(id=car_id)
            customer = Customer.objects.get(user=request.user)
            
            rating = request.POST.get('rating')
            message = request.POST.get('message')
            
            # Check if customer has already submitted feedback for this car
            existing_feedback = Feedback.objects.filter(customer=customer, car=car).first()
            
            if existing_feedback:
                # Update existing feedback
                existing_feedback.rating = rating
                existing_feedback.message = message
                existing_feedback.save()
                messages.success(request, 'Your feedback has been updated! Thank you.')
            else:
                # Create new feedback
                Feedback.objects.create(
                    customer=customer,
                    car=car,
                    rating=rating,
                    message=message
                )
                messages.success(request, 'Thank you for your feedback!')
            
            return redirect('car_detail', car_id=car_id)
            
        except Customer.DoesNotExist:
            messages.error(request, 'Customer profile not found. Please contact support.')
            return redirect('car_detail', car_id=car_id)
        except Exception as e:
            messages.error(request, f'Error submitting feedback: {str(e)}')
            return redirect('car_detail', car_id=car_id)
    
    return redirect('car_detail', car_id=car_id)

@login_required
def admin_customer_bookings(request, customer_id=None):
    # SIMPLE: Admin can view all customers or specific customer bookings
    if customer_id:
        customer = Customer.objects.get(id=customer_id)
        bookings = Booking.objects.filter(customer=customer).order_by('-pickup_date')
        title = f"Bookings for {customer.name}"
    else:
        customers = Customer.objects.all().order_by('-created_at')
        title = "All Customers"
        return render(request, 'admin/customers_list.html', {
            'customers': customers,
            'title': title
        })
    
    return render(request, 'admin/customer_bookings.html', {
        'customer': customer,
        'bookings': bookings,
        'title': title
    })

@login_required
def book_car(request, car_id):
    if request.method == 'POST':
        try:
            car = Car.objects.get(id=car_id)
            customer = Customer.objects.get(email=request.user.email)
            
            # Get form data
            pickup_date_str = request.POST.get('pickup_date')
            return_date_str = request.POST.get('return_date')
            pickup_location = request.POST.get('pickup_location', 'Car Castle Main Branch')
            
            # Convert strings to datetime (timezone-aware)
            pickup_date_naive = datetime.strptime(pickup_date_str, '%Y-%m-%dT%H:%M')
            return_date_naive = datetime.strptime(return_date_str, '%Y-%m-%dT%H:%M')
            
            # Make timezone-aware
            tz = pytz.timezone('Asia/Kolkata')
            pickup_date = tz.localize(pickup_date_naive)
            return_date = tz.localize(return_date_naive)
            
            # Create booking
            booking = Booking.objects.create(
                customer=customer,
                car=car,
                pickup_date=pickup_date,
                return_date=return_date,
                pickup_location=pickup_location,
                status='upcoming'
            )
            
            # Create payment
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                payment_method='Cash',
                payment_status='Pending'
            )
            
            # Mark car as unavailable
            car.available = False
            car.save()
            
            messages.success(request, f'Booking successful! Booking ID: {booking.booking_reference}')
            return redirect('welcome')
            
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('car_detail', car_id=car_id)


# ----------------------------REPORT VIEWS (Admin only)-----------------------------
from django.db.models import Count, Sum, Avg
from django.contrib.admin.views.decorators import staff_member_required
import calendar
import json
@staff_member_required
def report_dashboard(request):
    """Analytics dashboard with charts and data"""
    from django.db.models import Count, Sum
    from datetime import datetime, timedelta
    import json
    
    # Get filter parameters
    period = request.GET.get('period', 'month')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    chart_type = request.GET.get('chart_type', 'line')
    
    # Base stats
    total_bookings = Booking.objects.count()
    total_revenue = Payment.objects.filter(payment_status='Completed').aggregate(Sum('amount'))['amount__sum'] or 0
    total_cars = Car.objects.count()
    total_customers = Customer.objects.count()
    
    # Chart data - Bookings trend (last 12 months)
    from django.db.models.functions import TruncMonth
    monthly_bookings = Booking.objects.annotate(
        month=TruncMonth('pickup_date')
    ).values('month').annotate(
        count=Count('id'),
        revenue=Sum('total_price')
    ).order_by('month')[:12]
    
    chart_labels = [item['month'].strftime('%b %Y') if item['month'] else 'N/A' for item in monthly_bookings]
    bookings_data = [item['count'] for item in monthly_bookings]
    revenue_data = [float(item['revenue'] or 0) for item in monthly_bookings]
    
    # Status distribution
    status_counts = Booking.objects.values('status').annotate(count=Count('id'))
    status_labels = []
    status_data = []
    status_colors = []
    
    status_color_map = {
        'upcoming': '#ffc107',
        'active': '#28a745',
        'completed': '#6c757d',
        'cancelled': '#dc3545'
    }
    
    for item in status_counts:
        status_labels.append(item['status'].title())
        status_data.append(item['count'])
        status_colors.append(status_color_map.get(item['status'], '#17a2b8'))
    
    # Top cars by bookings
    top_cars_data = Booking.objects.values(
        'car__name', 'car__category__name'
    ).annotate(
        booking_count=Count('id'),
        revenue=Sum('total_price'),
        last_booked=Max('pickup_date')
    ).order_by('-booking_count')[:5]
    
    top_cars = []
    car_labels = []
    car_data = []
    for car in top_cars_data:
        top_cars.append({
            'name': car['car__name'],
            'category': car['car__category__name'],
            'booking_count': car['booking_count'],
            'revenue': car['revenue'] or 0,
            'last_booked': car['last_booked']
        })
        car_labels.append(car['car__name'][:15])
        car_data.append(car['booking_count'])
    
    # Daily revenue for last 30 days
    thirty_days_ago = datetime.now() - timedelta(days=30)
    daily_revenue = Payment.objects.filter(
        payment_date__gte=thirty_days_ago,
        payment_status='Completed'
    ).extra(
        {'day': "date(payment_date)"}
    ).values('day').annotate(
        total=Sum('amount')
    ).order_by('day')
    
    daily_labels = [item['day'].strftime('%d %b') for item in daily_revenue]
    daily_data = [float(item['total'] or 0) for item in daily_revenue]
    
    # Recent bookings
    recent_bookings = Booking.objects.select_related('customer', 'car').order_by('-created_at')[:20]
    
    context = {
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'total_cars': total_cars,
        'total_customers': total_customers,
        'chart_labels': json.dumps(chart_labels),
        'bookings_data': json.dumps(bookings_data),
        'revenue_data': json.dumps(revenue_data),
        'status_labels': json.dumps(status_labels),
        'status_data': json.dumps(status_data),
        'status_colors': json.dumps(status_colors),
        'car_labels': json.dumps(car_labels),
        'car_data': json.dumps(car_data),
        'daily_labels': json.dumps(daily_labels),
        'daily_data': json.dumps(daily_data),
        'top_cars': top_cars,
        'recent_bookings': recent_bookings,
        'period': period,
        'date_from': date_from,
        'date_to': date_to,
        'chart_type': chart_type,
    }
    
    return render(request, 'admin/report_dashboard.html', context)

@staff_member_required
def report_bookings(request):
    """Simple booking report"""
    # Get ALL bookings first for counts
    all_bookings = Booking.objects.all().select_related('customer', 'car')
    total = all_bookings.count()
    completed = all_bookings.filter(status='completed').count()
    upcoming = all_bookings.filter(status='upcoming').count()
    active = all_bookings.filter(status='active').count()
    cancelled = all_bookings.filter(status='cancelled').count()
    
    # THEN slice for display (only show recent 20)
    recent_bookings = all_bookings.order_by('-created_at')[:20]
    
    return render(request, 'admin/report_bookings.html', {
        'bookings': recent_bookings,
        'total': total,
        'completed': completed,
        'upcoming': upcoming,
        'active': active,
        'cancelled': cancelled,
        'now': datetime.now(),
    })



# -----------------------------------------CANCEL------------------------------



from django.http import JsonResponse
from django.views.decorators.http import require_POST

@login_required
@require_POST
def cancel_booking(request, booking_id):
    """Cancel a booking - Manual refund tracking (No API call)"""
    try:
        # Get the booking
        booking = Booking.objects.get(id=booking_id)
        
        # Check authorization
        if booking.customer.user != request.user:
            return JsonResponse({
                'success': False, 
                'message': 'You are not authorized to cancel this booking.'
            })
        
        # Check if booking can be cancelled
        if booking.status != 'upcoming':
            return JsonResponse({
                'success': False, 
                'message': 'Only upcoming bookings can be cancelled.'
            })
        
        # Update booking status
        booking.status = 'cancelled'
        booking.save()
        
        # Make the car available again
        car = booking.car
        car.available = True
        car.save()
        
        # Update payment status
        try:
            payment = Payment.objects.get(booking=booking)
            payment.payment_status = 'Refund Initiated'
            payment.refund_processed = True
            payment.save()
        except Payment.DoesNotExist:
            pass
        
        # Success message with refund amount
        refund_amount = float(booking.total_price) if booking.total_price else 0
        
        return JsonResponse({
            'success': True, 
            'message': f'Booking cancelled successfully! Your refund of ₹{refund_amount} will be credited within 5-7 business days.',
            'booking_reference': booking.booking_reference,
            'status': 'cancelled',
            'refund_amount': refund_amount
        })
        
    except Booking.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'message': 'Booking not found.'
        })
    except Exception as e:
        return JsonResponse({
            'success': False, 
            'message': f'Error: {str(e)}'
        })
        
    # @login_required
# @require_POST
# def cancel_booking(request, booking_id):
#     """Cancel a booking and update status"""
#     try:
#         # Get the booking
#         booking = Booking.objects.get(id=booking_id)
        
#         # Check if the booking belongs to the logged-in user
#         if booking.customer.user != request.user:
#             return JsonResponse({
#                 'success': False, 
#                 'message': 'You are not authorized to cancel this booking.'
#             })
        
#         # Check if booking can be cancelled (only upcoming bookings)
#         if booking.status != 'upcoming':
#             return JsonResponse({
#                 'success': False, 
#                 'message': 'Only upcoming bookings can be cancelled.'
#             })
        
#         # Update booking status
#         booking.status = 'cancelled'
#         booking.save()
        
#         # Make the car available again
#         car = booking.car
#         car.available = True
#         car.save()
        
#         # Update payment status if exists
#         try:
#             payment = Payment.objects.get(booking=booking)
#             payment.payment_status = 'Cancelled'
#             payment.save()
#         except Payment.DoesNotExist:
#             pass
        
#         return JsonResponse({
#             'success': True, 
#             'message': 'Booking cancelled successfully!',
#             'booking_reference': booking.booking_reference,
#             'status': 'cancelled'
#         })
        
#     except Booking.DoesNotExist:
#         return JsonResponse({
#             'success': False, 
#             'message': 'Booking not found.'
#         })
#     except Exception as e:
#         return JsonResponse({
#             'success': False, 
#             'message': f'Error cancelling booking: {str(e)}'
#         })
# -------------------------------------------------------------------------------------

@staff_member_required
def report_revenue(request):
    """Simple revenue report"""
    # Get ALL payments first
    all_payments = Payment.objects.filter(payment_status='Completed').select_related('booking__customer')
    total = all_payments.aggregate(Sum('amount'))['amount__sum'] or 0
    count = all_payments.count()
    avg = total / count if count > 0 else 0
    
    # THEN slice for display
    recent_payments = all_payments.order_by('-payment_date')[:20]
    
    # Payment method breakdown
    method_stats = []
    methods = all_payments.values('payment_method').distinct()
    for method in methods:
        method_name = method['payment_method']
        method_total = all_payments.filter(payment_method=method_name).aggregate(Sum('amount'))['amount__sum'] or 0
        method_count = all_payments.filter(payment_method=method_name).count()
        method_stats.append({
            'payment_method': method_name,
            'total': method_total,
            'count': method_count
        })
    
    return render(request, 'admin/report_revenue.html', {
        'payments': recent_payments,
        'total_revenue': total,
        'total_transactions': count,
        'avg_transaction': avg,
        'method_stats': method_stats,
        'now': datetime.now(),
    })

    