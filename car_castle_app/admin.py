# car_castle_app/admin.py
from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.utils import timezone
from django.utils.html import format_html, mark_safe
from .models import Customer, Category, Car, Booking, Payment, Feedback

# Unregister default Group
admin.site.unregister(Group)

# Custom Admin Site Header
admin.site.site_header = "CAR CASTLE ADMINISTRATION"
admin.site.site_title = "Car Castle Admin Portal"
admin.site.index_title = "Welcome to Car Castle Admin Panel"

# Custom Admin Classes with Image Previews

class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'contact_no', 'dob', 'age', 'profile_pic_preview', 'license_preview', 'created_at']
    search_fields = ['name', 'email', 'contact_no']
    list_filter = ['dob', 'created_at']
    readonly_fields = ['created_at', 'user', 'age', 'profile_pic_display', 'license_display']
    list_per_page = 20
    
    # Custom methods for list view
    def profile_pic_preview(self, obj):
        if obj.profile_picture:
            return format_html('<img src="{}" width="50" height="50" style="border-radius: 50%; border: 2px solid #ccc;" />', 
                              obj.profile_picture.url)
        return "No Photo"
    profile_pic_preview.short_description = 'Profile Pic'
    
    def license_preview(self, obj):
        if obj.license_photo:
            return format_html('<img src="{}" width="100" height="50" style="border: 1px solid #ddd;" />', 
                              obj.license_photo.url)
        return "No License"
    license_preview.short_description = 'License'
    
    # Custom methods for detail view
    def profile_pic_display(self, obj):
        if obj.profile_picture:
            return format_html('<div style="text-align: center;"><img src="{}" width="150" height="150" style="border-radius: 50%; border: 3px solid #e31e24; margin: 10px;" /><br><small>{}</small></div>', 
                              obj.profile_picture.url, obj.profile_picture.name)
        return "No Profile Picture Uploaded"
    profile_pic_display.short_description = 'Profile Picture Preview'
    
    def license_display(self, obj):
        if obj.license_photo:
            # Check if it's an image (not PDF)
            if obj.license_photo.name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
                return format_html('<div style="text-align: center;"><img src="{}" width="300" style="border: 2px solid #ddd; margin: 10px;" /><br><small>{}</small></div>', 
                                  obj.license_photo.url, obj.license_photo.name)
            else:
                # For PDF or other files
                return format_html('<div style="text-align: center;"><i class="fas fa-file-pdf" style="font-size: 100px; color: #e31e24;"></i><br><strong>{}</strong><br><a href="{}" target="_blank">View File</a></div>', 
                                  obj.license_photo.name, obj.license_photo.url)
        return "No License Photo Uploaded"
    license_display.short_description = 'License Photo Preview'
    
    # Custom field to show age
    def age(self, obj):
        return obj.age
    age.short_description = 'Age'
    
    # Fieldsets for detail view
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'name', 'email', 'contact_no', 'dob', 'age', 'created_at')
        }),
        ('Profile Picture', {
            'fields': ('profile_picture', 'profile_pic_display')
        }),
        ('License Photo', {
            'fields': ('license_photo', 'license_display')
        }),
    )
    
    # Actions including delete
    actions = ['delete_selected']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return True  # Changed to True so you can edit customers
    
    def has_delete_permission(self, request, obj=None):
        return True

class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'car_count']
    search_fields = ['name']
    list_per_page = 20
    
    def car_count(self, obj):
        return obj.car_set.count()
    car_count.short_description = 'Number of Cars'

class CarAdmin(admin.ModelAdmin):
    list_display = ['name', 'car_number', 'car_type', 'rent_per_hour', 'available', 
                   'category', 'Fuel', 'Transmission', 'car_photo_preview']
    list_filter = ['category', 'car_type', 'available', 'Fuel', 'Transmission', 'Model_Year']
    search_fields = ['name', 'car_number', 'description']
    list_editable = ['rent_per_hour', 'available']
    readonly_fields = ['car_photo_display']
    
    # Car photo preview in list
    def car_photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" width="50" height="30" style="border: 1px solid #ddd;" />', 
                              obj.photo.url)
        return "No Photo"
    car_photo_preview.short_description = 'Photo'
    
    # Car photo in detail view
    def car_photo_display(self, obj):
        if obj.photo:
            return format_html('<div style="text-align: center;"><img src="{}" width="300" style="border: 2px solid #ddd; margin: 10px;" /><br><small>{}</small></div>', 
                              obj.photo.url, obj.photo.name)
        return "No Car Photo Uploaded"
    car_photo_display.short_description = 'Car Photo Preview'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'name', 'car_number', 'car_type', 'photo', 'car_photo_display', 'description')
        }),
        ('Specifications', {
            'fields': ('Engine_Power', 'Exterior_Color', 'Transmission', 'Mileage', 
                      'Fuel', 'seats', 'Interior', 'Model_Year')
        }),
        ('Rental Information', {
            'fields': ('rent_per_hour', 'available')
        }),
    )
    list_per_page = 20
    
    actions = ['make_available', 'make_unavailable', 'delete_selected']
    
    def make_available(self, request, queryset):
        queryset.update(available=True)
        self.message_user(request, f"{queryset.count()} cars marked as available.")
    make_available.short_description = "Mark selected cars as available"
    
    def make_unavailable(self, request, queryset):
        queryset.update(available=False)
        self.message_user(request, f"{queryset.count()} cars marked as unavailable.")
    make_unavailable.short_description = "Mark selected cars as unavailable"

class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_reference', 'customer_name', 'car_name', 'pickup_date', 'return_date', 
                   'booking_status', 'total_price', 'created_at']
    list_filter = ['status', 'pickup_date', 'created_at']
    search_fields = ['booking_reference', 'customer__name', 'car__name']
    readonly_fields = ['booking_details']
    list_per_page = 20
    
    def customer_name(self, obj):
        return obj.customer.name
    customer_name.short_description = 'Customer'
    
    def car_name(self, obj):
        return obj.car.name
    car_name.short_description = 'Car'
    
    def booking_status(self, obj):
        status_colors = {
            'upcoming': 'blue',
            'active': 'green',
            'completed': 'gray',
            'cancelled': 'red'
        }
        color = status_colors.get(obj.status, 'black')
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', 
                          color, obj.status.title())
    booking_status.short_description = 'Status'
    
    def booking_details(self, obj):
        return format_html('''
            <div style="padding: 10px; background: #f9f9f9; border-radius: 5px;">
                <h3>Booking Details</h3>
                <p><strong>Reference:</strong> {}</p>
                <p><strong>Customer:</strong> {} ({})</p>
                <p><strong>Car:</strong> {} - {}</p>
                <p><strong>Pickup:</strong> {} at {}</p>
                <p><strong>Return:</strong> {} at {}</p>
                <p><strong>Total Hours:</strong> {} hours</p>
                <p><strong>Total Price:</strong> ₹{}</p>
                <p><strong>Status:</strong> {}</p>
            </div>
        ''', 
        obj.booking_reference,
        obj.customer.name, obj.customer.email,
        obj.car.name, obj.car.car_number,
        obj.pickup_date.date(), obj.pickup_date.time(),
        obj.return_date.date(), obj.return_date.time(),
        obj.total_hours,
        obj.total_price,
        obj.status.title())
    booking_details.short_description = 'Booking Information'

# 
# class PaymentAdmin(admin.ModelAdmin):
#     list_display = ['booking_reference', 'amount', 'payment_method', 'payment_status', 
#                    'transaction_id', 'payment_date']
#     list_filter = ['payment_status', 'payment_method', 'payment_date']
#     search_fields = ['booking__booking_reference', 'transaction_id']
#     readonly_fields = ['booking', 'amount', 'payment_method', 'payment_date', 'transaction_id']
#     list_per_page = 20
    
#     def booking_reference(self, obj):
#         return obj.booking.booking_reference
#     booking_reference.short_description = 'Booking Ref'
    
#     # Add this method to remove the Add button
#     def has_add_permission(self, request):
#         return False  # This removes the Add button and prevents new payment creation
    
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['booking_reference', 'amount', 'payment_method', 'payment_status', 
                   'refund_processed', 'transaction_id', 'payment_date']  # Added refund_processed
    list_filter = ['payment_status', 'payment_method', 'payment_date', 'refund_processed']
    search_fields = ['booking__booking_reference', 'transaction_id']
    readonly_fields = ['booking', 'amount', 'payment_method', 'payment_date', 'transaction_id']
    list_per_page = 20
    
    # Add this action 👇
    actions = ['mark_refund_processed']
    
    def mark_refund_processed(self, request, queryset):
        """Mark selected payments as refund processed"""
        updated = queryset.update(refund_processed=True, payment_status='Refunded')
        self.message_user(request, f"{updated} payment(s) marked as refund processed.")
    mark_refund_processed.short_description = "Mark selected as refund processed"
    
    def booking_reference(self, obj):
        return obj.booking.booking_reference
    booking_reference.short_description = 'Booking Ref'

    def has_add_permission(self, request):
        return False

    
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['customer_name', 'car_name', 'rating_stars', 'short_message', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['customer__name', 'car__name', 'message']
    readonly_fields = ['customer', 'car', 'rating', 'message', 'created_at']
    list_per_page = 20
    
    def customer_name(self, obj):
        return obj.customer.name
    customer_name.short_description = 'Customer'
    
    def car_name(self, obj):
        return obj.car.name
    car_name.short_description = 'Car'
    
    def rating_stars(self, obj):
        stars = '★' * obj.rating + '☆' * (5 - obj.rating)
        return format_html('<span style="color: gold; font-size: 16px;">{}</span>', stars)
    rating_stars.short_description = 'Rating'
    
    def short_message(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message
    short_message.short_description = 'Message'

    def has_add_permission(self, request):
        return False

# Custom User Admin
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined', 'last_login']
    list_filter = ['is_staff', 'is_superuser', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    readonly_fields = ['date_joined', 'last_login', 'password']
    list_per_page = 20

# Register models with custom admin classes
admin.site.register(Customer, CustomerAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(Car, CarAdmin)
admin.site.register(Booking, BookingAdmin)
admin.site.register(Payment, PaymentAdmin)
admin.site.register(Feedback, FeedbackAdmin)

# Re-register User with custom admin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)