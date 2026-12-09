from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid


class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, unique=True)
    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        ADMIN = 'ADMIN', 'Admin'
    role = models.CharField(max_length=15, choices=Role.choices, default=Role.CUSTOMER)
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username","phone_number"]
    
    def __str__(self):
        return self.email
    
    
    
class Account(models.Model):
    class AccountType(models.TextChoices):
        CURRENT = 'CURRENT', 'Current'
        SAVINGS = 'SAVINGS', 'Savings'
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        FROZEN = 'FROZEN', 'Frozen'
        CLOSED = 'CLOSED', 'Closed'
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name='accounts')
    account_number = models.CharField(max_length=20, unique=True)
    account_type = models.CharField(max_length=15, choices=AccountType.choices)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    currency = models.CharField(max_length=3,default='INR')
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        constraints = [models.UniqueConstraint(
            fields=['user','account_type'], name = 'unique_account_type_per_user' 
        ) ]
    
    def __str__(self):
        return self.account_number
    
    
class Beneficiary(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE, related_name='beneficiaries')
    beneficiary = models.ForeignKey(User, on_delete=models.CASCADE, related_name='added_as_beneficiary')
    nickname = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(
            fields=['user','beneficiary'], name = 'unique_beneficiary_per_user'
        )     
        ]
        
    def __str__(self):
        return f"{self.user.email} | {self.beneficiary.email}"
    
    
    
    
class Transaction(models.Model):
    class TransactionType(models.TextChoices):
        TRANSFER = "TRANSFER", "Transfer"
    class TransactionStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'
    sender_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='sent_transactions')
    receiver_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='received_transactions')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices, default=TransactionType.TRANSFER)
    status = models.CharField(max_length=20, choices=TransactionStatus.choices, default=TransactionStatus.PENDING)
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return str(self.reference)
    
    

class IdempotencyKey(models.Model):
    key = models.UUIDField(unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='idempotency_keys')
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='idempotency_record')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return str(self.key)
    
class TransactionDisputes(models.Model):
    class DisputeStatus(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        RESOLVED = 'RESOLVED', 'Resolved'
        REJECTED = 'REJECTED', 'Rejected'
    transaction = models.OneToOneField(Transaction, on_delete=models.PROTECT, related_name='dispute')
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=DisputeStatus.choices, default=DisputeStatus.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Dispute for Transaction {self.transaction.id}"
    
    
class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.action} - {self.created_at}"
    