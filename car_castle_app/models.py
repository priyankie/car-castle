# from django.db import models
# from django.contrib.auth.models import User
# from datetime import date
# import uuid

# class Customer(models.Model):
#     user = models.OneToOneField(User, on_delete=models.CASCADE)
#     name = models.CharField(max_length=100)
#     email = models.EmailField(unique=True)
#     contact_no = models.CharField(max_length=10)
#     dob = models.DateField()
#     profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
#     license_photo = models.ImageField(upload_to='licenses/', blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)
    
#     def __str__(self):
#         return self.name
    
#     @property
#     def age(self):
#         today = date.today()
#         return today.year - self.dob.year - ((today.month, today.day) < (self.dob.month, self.dob.day))

# class Category(models.Model):
#     name = models.CharField(max_length=100)
    
#     def __str__(self):
#         return self.name
    
#     @property
#     def car_count(self):
#         return self.car_set.filter(available=True).count()

# class Car(models.Model):
#     category = models.ForeignKey(Category, on_delete=models.CASCADE)
#     name = models.CharField(max_length=200)
#     car_number = models.CharField(max_length=20, unique=True)
#     car_type = models.CharField(max_length=100)
#     photo = models.ImageField(upload_to='cars/')
#     description = models.TextField()
    
#     # Specifications
#     Engine_Power = models.CharField(max_length=50, blank=True)
#     Exterior_Color = models.CharField(max_length=50, blank=True)
#     Transmission = models.CharField(max_length=50, default='Automatic')
#     Mileage = models.CharField(max_length=50, blank=True)
#     Fuel = models.CharField(max_length=50, default='Petrol')
#     seats = models.IntegerField(default=5)
#     Interior = models.CharField(max_length=100, default='Leather')
#     Model_Year = models.IntegerField(default=2024)
    
#     # Rental Information
#     rent_per_hour = models.DecimalField(max_digits=10, decimal_places=2)
#     available = models.BooleanField(default=True)
    
#     def __str__(self):
#         return f"{self.name} ({self.car_number})"
    
#     def get_rent_per_day(self):
#         return self.rent_per_hour * 24

# class Booking(models.Model):
#     STATUS_CHOICES = [
#         ('upcoming', 'Upcoming'),
#         ('active', 'Active'),
#         ('completed', 'Completed'),
#         ('cancelled', 'Cancelled'),
#     ]
    
#     customer = models.ForeignKey('Customer', on_delete=models.CASCADE)
#     car = models.ForeignKey('Car', on_delete=models.CASCADE)
#     pickup_date = models.DateTimeField()
#     return_date = models.DateTimeField()
#     pickup_location = models.CharField(max_length=200, default='Car Castle Main Branch')
#     dropoff_location = models.CharField(max_length=200, blank=True, null=True)
#     total_hours = models.IntegerField(default=0)
#     total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
#     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
#     created_at = models.DateTimeField(auto_now_add=True)
#     booking_reference = models.CharField(max_length=20, unique=True, default='CC-TEMP')
    
#     def save(self, *args, **kwargs):
#         if self.booking_reference == 'CC-TEMP':
#             self.booking_reference = f"CC-{uuid.uuid4().hex[:8].upper()}"
        
#         if self.pickup_date and self.return_date:
#             delta = self.return_date - self.pickup_date
#             self.total_hours = int(delta.total_seconds() / 3600)
            
#         if self.total_hours and self.car:
#             self.total_price = self.total_hours * self.car.rent_per_hour
        
#         super().save(*args, **kwargs)
    
#     def __str__(self):
#         return f"{self.customer.name} - {self.car.name} - {self.booking_reference}"

# # class Payment(models.Model):
# #     booking = models.OneToOneField(Booking, on_delete=models.CASCADE)
# #     amount = models.DecimalField(max_digits=10, decimal_places=2)
# #     payment_method = models.CharField(max_length=50, default='Cash')
# #     payment_status = models.CharField(max_length=50, default='Pending')
# #     transaction_id = models.CharField(max_length=100, blank=True)
# #     payment_date = models.DateTimeField(auto_now_add=True)
# #         # JUST ADD THIS ONE LINE 👇
# #     refund_processed = models.BooleanField(default=False)  # Track if refund is done
    
# #     def __str__(self):
# #         return f"Payment for {self.booking.booking_reference}"
    
# #     def save(self, *args, **kwargs):
# #         if not self.transaction_id:
# #             self.transaction_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
# #         super().save(*args, **kwargs)

# # class Feedback(models.Model):
# #     customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
# #     car = models.ForeignKey(Car, on_delete=models.CASCADE)
# #     rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
# #     message = models.TextField()
# #     created_at = models.DateTimeField(auto_now_add=True)
    
# #     def __str__(self):
# #         return f"Feedback from {self.customer.name} - {self.rating} stars"
# class Payment(models.Model):
#     booking = models.OneToOneField(Booking, on_delete=models.CASCADE)
#     amount = models.DecimalField(max_digits=10, decimal_places=2)
#     payment_method = models.CharField(max_length=50, default='Cash')
#     payment_status = models.CharField(max_length=50, default='Pending')
#     transaction_id = models.CharField(max_length=100, blank=True)
#     payment_date = models.DateTimeField(auto_now_add=True)
#     refund_processed = models.BooleanField(default=False)  # ADD THIS LINE
    
#     def __str__(self):
#         return f"Payment for {self.booking.booking_reference}"
    
#     def save(self, *args, **kwargs):
#         if not self.transaction_id:
#             self.transaction_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
#         super().save(*args, **kwargs)



from django.db import models
from django.contrib.auth.models import User
from datetime import date
import uuid

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    contact_no = models.CharField(max_length=10)
    dob = models.DateField()
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    license_photo = models.ImageField(upload_to='licenses/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    @property
    def age(self):
        today = date.today()
        return today.year - self.dob.year - ((today.month, today.day) < (self.dob.month, self.dob.day))

class Category(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name
    
    @property
    def car_count(self):
        return self.car_set.filter(available=True).count()

class Car(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    car_number = models.CharField(max_length=20, unique=True)
    car_type = models.CharField(max_length=100)
    photo = models.ImageField(upload_to='cars/')
    description = models.TextField()
    
    # Specifications
    Engine_Power = models.CharField(max_length=50, blank=True)
    Exterior_Color = models.CharField(max_length=50, blank=True)
    Transmission = models.CharField(max_length=50, default='Automatic')
    Mileage = models.CharField(max_length=50, blank=True)
    Fuel = models.CharField(max_length=50, default='Petrol')
    seats = models.IntegerField(default=5)
    Interior = models.CharField(max_length=100, default='Leather')
    Model_Year = models.IntegerField(default=2024)
    
    # Rental Information
    rent_per_hour = models.DecimalField(max_digits=10, decimal_places=2)
    available = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} ({self.car_number})"
    
    def get_rent_per_day(self):
        return self.rent_per_hour * 24

class Booking(models.Model):
    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE)
    car = models.ForeignKey('Car', on_delete=models.CASCADE)
    pickup_date = models.DateTimeField()
    return_date = models.DateTimeField()
    pickup_location = models.CharField(max_length=200, default='Car Castle Main Branch')
    dropoff_location = models.CharField(max_length=200, blank=True, null=True)
    total_hours = models.IntegerField(default=0)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
    created_at = models.DateTimeField(auto_now_add=True)
    booking_reference = models.CharField(max_length=20, unique=True, default='CC-TEMP')
    
    def save(self, *args, **kwargs):
        if self.booking_reference == 'CC-TEMP':
            self.booking_reference = f"CC-{uuid.uuid4().hex[:8].upper()}"
        
        if self.pickup_date and self.return_date:
            delta = self.return_date - self.pickup_date
            self.total_hours = int(delta.total_seconds() / 3600)
            
        if self.total_hours and self.car:
            self.total_price = self.total_hours * self.car.rent_per_hour
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.customer.name} - {self.car.name} - {self.booking_reference}"

class Payment(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=50, default='Cash')
    payment_status = models.CharField(max_length=50, default='Pending')
    transaction_id = models.CharField(max_length=100, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    refund_processed = models.BooleanField(default=False)  # ADD THIS FOR REFUND
    
    def __str__(self):
        return f"Payment for {self.booking.booking_reference}"
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

class Feedback(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    car = models.ForeignKey(Car, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Feedback from {self.customer.name} - {self.rating} stars"