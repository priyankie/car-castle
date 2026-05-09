import os 
import django 
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'car_castle.settings') 
django.setup() 
from car_castle_app.models import Customer 
from django.contrib.auth.models import User 
ECHO is on.
print("=== CUSTOMERS IN DATABASE ===") 
for c in Customer.objects.all()[:5]:  # Show first 5 
    print(f"ID: {c.id}, Name: {c.name}, Email: {c.email}, Password: {c.password}") 
    print(f"  Profile Pic: {c.profile_picture}") 
    print(f"  License Pic: {c.license_photo}") 
ECHO is on.
print("\\n=== DJANGO USERS ===") 
for u in User.objects.all()[:5]: 
    print(f"ID: {u.id}, Username: {u.username}, Email: {u.email}") 
