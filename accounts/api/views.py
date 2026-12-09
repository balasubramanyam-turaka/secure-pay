from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.core.mail import send_mail

from . import serializers
from accounts.models import User, Account, Beneficiary, Transaction, IdempotencyKey, TransactionDisputes, AuditLog
import uuid

from decimal import Decimal
from django.db import transaction
from rest_framework import serializers as drf_serializers

from .permissions import IsAdminUser

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter

from drf_spectacular.utils import extend_schema



def create_audit_log(user,action,description=""):
  AuditLog.objects.create(user=user, action=action, description=description)
  
def send_transaction_email(user, transaction):
  send_mail(
    subject= 'SecurePay - Transaction Successful',
    message= (
      f'Hello {user.first_name},\n\n'
      f'Your transaction was successful.\n\n'
      f'Amount: ₹{transaction.amount}\n'
      f'Transaction Reference: {transaction.reference}\n'
      f'Status: {transaction.status}\n\n'
       "Thank you for using SecurePay."
    ),
    from_email= 'no-reply@securepay.com',
    recipient_list=[user.email],
  )

def send_low_balance_email(user, account):
  if account.balance < Decimal("1000.00"):
    send_mail(
    subject="SecurePay - Low Balance Alert",
    message=(
        f"Hello {user.first_name},\n\n"
        f"Your account balance is low.\n\n"
        f"Account: {account.account_number}\n"
        f"Current Balance: ₹{account.balance}\n\n"
        "Please maintain sufficient balance in your account."
    ),
    from_email="no-reply@securepay.com",
    recipient_list=[user.email],
  )



@extend_schema(
    tags=["Users"],
    description="Register a new SecurePay user."
)
class RegisterView(generics.CreateAPIView):
  queryset = User.objects.all()
  serializer_class = serializers.RegisterSerializer
  permission_classes = [ AllowAny ]




@extend_schema(
    tags=["Users"],
    description="Retrieve or update the authenticated user's profile."
)  
class ProfileView(generics.RetrieveUpdateAPIView):  
  serializer_class = serializers.UserSerializer
  permission_classes = [IsAuthenticated]
  def get_object(self):
      return self.request.user
  



def generate_account_number():
  return str(uuid.uuid4().int)[:12]

@extend_schema(
    tags=["Accounts"],
    description="List the authenticated user's accounts or create a new account."
)
class AccountListCreateView(generics.ListCreateAPIView):
  serializer_class = serializers.AccountSerializer
  permission_classes = [IsAuthenticated]
  
  def get_queryset(self):
    if getattr(self, "swagger_fake_view", False):
        return Account.objects.none()
    return Account.objects.filter(user=self.request.user).order_by("id")
  def perform_create(self,serializer):
    serializer.save(
      user = self.request.user,
      account_number = generate_account_number()
    )



  
@extend_schema(
    tags=["Accounts"],
    description="Retrieve details of an account belonging to the authenticated user."
) 
class AccountDetailView(generics.RetrieveAPIView):
  serializer_class = serializers.AccountSerializer
  permission_classes = [IsAuthenticated]
  def get_queryset(self):
    if getattr(self, "swagger_fake_view", False):
            return Account.objects.none()
    return Account.objects.filter(user=self.request.user)
  




@extend_schema(
    tags=["Beneficiaries"],
    description="List or create beneficiaries for the authenticated user."
)
class BeneficiaryListCreate(generics.ListCreateAPIView):
  serializer_class = serializers.BeneficiarySerializer
  permission_classes = [IsAuthenticated]
  
  def get_queryset(self):
    if getattr(self, "swagger_fake_view", False):
        return Beneficiary.objects.none()
    return Beneficiary.objects.filter(user=self.request.user)
   
  def perform_create(self, serializer):
    beneficiary = serializer.validated_data['beneficiary']
    if beneficiary == self.request.user :
      raise drf_serializers.ValidationError('You cannot add yourself as a beneficiary')
    
    serializer.save(
      user = self.request.user
    )




    
@extend_schema(
    tags=["Transactions"],
    description="Create a new transaction or view transactions belonging to the authenticated user."
)  
class TransactionListCreate(generics.ListCreateAPIView):
  serializer_class = serializers.TransactionSerializer
  permission_classes = [IsAuthenticated]
  filterset_fields = ['status','transaction_type',]
  filter_backends = [DjangoFilterBackend, SearchFilter,]
  search_fields = ['reference',]
  
  
  def get_queryset(self):
    if getattr(self, "swagger_fake_view", False):
        return Transaction.objects.none()
    return Transaction.objects.filter(sender_account__user=self.request.user).order_by("-created_at", "-id")
  
  @transaction.atomic
  def perform_create(self, serializer):
    sender_account = Account.objects.select_for_update().get(id = serializer.validated_data['sender_account'].id)
    receiver_account =Account.objects.select_for_update().get(id = serializer.validated_data['receiver_account'].id)
    amount = serializer.validated_data['amount']
    idempotency_key = serializer.validated_data['idempotency_key']
    
    existing_key = IdempotencyKey.objects.filter(key=idempotency_key,user=self.request.user).first()
    if existing_key : 
      raise drf_serializers.ValidationError('This transaction has already been processed')
    
    if sender_account.user != self.request.user :
      raise drf_serializers.ValidationError('You can only transfer from your own account')
    if sender_account == receiver_account :
      raise drf_serializers.ValidationError('Sender and receiver accounts cannot be the same')
    
    if sender_account.status != Account.Status.ACTIVE:
      raise drf_serializers.ValidationError('Sender account is not active')
    if receiver_account.status != Account.Status.ACTIVE:
      raise drf_serializers.ValidationError('Receiver account is not active')
    
    if amount <= Decimal("0.00"):
      raise drf_serializers.ValidationError('Transfer amount should be greater than zero')
    if sender_account.balance < amount :
      raise drf_serializers.ValidationError('Insufficient balance')
    sender_account.balance -= amount
    receiver_account.balance += amount

    sender_account.save()
    receiver_account.save()
    transaction_obj = serializer.save(status=Transaction.TransactionStatus.COMPLETED)
    send_low_balance_email(sender_account.user,sender_account)
    send_transaction_email(self.request.user, transaction_obj)
    
    IdempotencyKey.objects.create(key=idempotency_key, user=self.request.user, transaction=transaction_obj)
    



    
@extend_schema(
    tags=["Admin"],
    description="Allow an admin to view all registered users."
)    
class AdminUserListView(generics.ListAPIView):
  queryset = User.objects.all()
  serializer_class = serializers.UserSerializer
  permission_classes = [IsAdminUser]




  
@extend_schema(
    tags=["Admin"],
    description="Allow an admin to view all user accounts."
)  
class AdminAccountListView(generics.ListAPIView):
  queryset = Account.objects.all().order_by("id")
  serializer_class = serializers.AccountSerializer
  permission_classes = [IsAdminUser]




  
@extend_schema(
    tags=["Admin"],
    description="Allow an admin to freeze or unfreeze a user account."
) 
class AdminAccountStatusView(generics.UpdateAPIView):
  queryset = Account.objects.all()
  serializer_class = serializers.AccountSerializer
  permission_classes = [IsAdminUser]
  lookup_field = "pk"
  
  def update(self,request, *args, **kwargs):
    account = self.get_object()
    new_status = request.data.get("status")
    if new_status not in [Account.Status.ACTIVE, Account.Status.FROZEN]:
      return Response({"detail": "Invalid account status."},status=400)
    
    account.status = new_status
    account.save()
    
    create_audit_log(request.user, "ACCOUNT_STATUS_CHANGED", f"Account {account.account_number} changed to {new_status}")
    
    serializer = self.get_serializer(account)
    return Response(serializer.data)





@extend_schema(
    tags=["Admin"],
    description="Allow an admin to view transaction records."
)
class AdminTransactionListView(generics.ListAPIView):
  queryset = Transaction.objects.all().order_by("-created_at")
  serializer_class = serializers.TransactionSerializer
  permission_classes = [IsAdminUser]






@extend_schema(
    tags=["Transaction Disputes"],
    description="Create and view transaction disputes for the authenticated user."
)  
class TransactionDisputeListCreateView(generics.ListCreateAPIView):
  serializer_class = serializers.TransactionDisputeSerializer
  permission_classes = [IsAuthenticated]
  
  def get_queryset(self):
    if getattr(self, "swagger_fake_view", False):
        return TransactionDisputes.objects.none()
    return TransactionDisputes.objects.filter(transaction__sender_account__user=self.request.user)
  
  def perform_create(self, serializer):
    transaction = serializer.validated_data['transaction']
    if transaction.sender_account.user != self.request.user :
      raise drf_serializers.ValidationError('You can only dispute your own transactions')
    if transaction.status != Transaction.TransactionStatus.COMPLETED:
      raise drf_serializers.ValidationError('Only completed transactions can be disputed')
    if hasattr(transaction, 'dispute'):
      raise drf_serializers.ValidationError('This transaction already has a dispute')
    
    serializer.save()





@extend_schema(
    tags=["Admin"],
    description="Allow an admin to view all transaction disputes."
)   
class AdminDisputeListView(generics.ListAPIView):
  queryset = TransactionDisputes.objects.all().order_by("-created_at")
  serializer_class =serializers.TransactionDisputeSerializer
  permission_classes = [IsAdminUser]




  
@extend_schema(
    tags=["Admin"],
    description="Allow an admin to update the status of a transaction dispute."
) 
class AdminDisputeStatusView(generics.UpdateAPIView):
  queryset = TransactionDisputes.objects.all()
  serializer_class = serializers.TransactionDisputeSerializer
  permission_classes = [IsAdminUser]
  
  def update(self, request, *args, **kwargs):
    dispute = self.get_object()
    
    new_status = request.data.get('status')
    if new_status not in [TransactionDisputes.DisputeStatus.REJECTED , TransactionDisputes.DisputeStatus.RESOLVED]:
      raise serializers.ValidationError("Invalid dispute status")
    
    dispute.status = new_status
    dispute.save()
    
    serializer = self.get_serializer(dispute)
    return Response(serializer.data)

    
    