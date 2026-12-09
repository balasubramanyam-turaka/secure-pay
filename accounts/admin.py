from django.contrib import admin
from .models import User, Account, Beneficiary, AuditLog


admin.site.register(User)
admin.site.register(Account)
admin.site.register(Beneficiary)
admin.site.register(AuditLog)