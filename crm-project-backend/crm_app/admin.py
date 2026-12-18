
from django.contrib import admin
from .models import Activity, Contact, Customer, Lead, Team

admin.site.register(Customer)
admin.site.register(Contact)
admin.site.register(Lead)
admin.site.register(Activity)
admin.site.register(Team)