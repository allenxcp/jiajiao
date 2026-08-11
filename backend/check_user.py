import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from apps.users.models import User, StudentProfile

u = User.objects.first()
print('=== User Info ===')
if u:
    print(f'ID: {u.id}')
    print(f'username: {u.username}')
    print(f'phone: {u.phone}')
    print(f'role: {u.role}')
    print(f'avatar: {u.avatar}')
    print(f'email: {u.email}')
    print(f'created_at: {u.created_at}')
    
    sp = StudentProfile.objects.filter(user=u).first()
    print('\n=== StudentProfile ===')
    if sp:
        print(f'province: {sp.province}')
        print(f'city: {sp.city}')
        print(f'grade: {sp.grade}')
        print(f'school: {sp.school}')
        print(f'subjects: {sp.subjects}')
        print(f'preferred_time: {sp.preferred_time}')
        print(f'created_at: {sp.created_at}')
        print(f'updated_at: {sp.updated_at}')
    else:
        print('No StudentProfile found')
else:
    print('No user found')
