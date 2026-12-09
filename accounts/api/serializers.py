from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import Account,Beneficiary, Transaction, TransactionDisputes

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
  password = serializers.CharField(write_only=True, min_length=8)
  confirm_password = serializers.CharField(write_only=True)
  
  class Meta:
    model = User
    fields = [
      "email",
      "username",
      "first_name",
      "last_name",
      "phone_number",
      "password",
      "confirm_password"
    ]
    
  def validate(self,data):
    if data["password"] != data["confirm_password"]:
      raise serializers.ValidationError("Passwords do not matched")
    return data
  
  def create(self,validated_data):
    validated_data.pop("confirm_password")
    password= validated_data.pop("password")
    user = User(**validated_data)
    user.set_password(password)
    user.save()
    return user
      
      
class UserSerializer(serializers.ModelSerializer):
  class Meta:
    model = User
    fields = [
      "id",
      "email",
      "username",
      "first_name",
      "last_name",
      "phone_number",
      "role",
      "is_email_verified",
      "created_at",      
    ]
    read_only_fields = [
      "id",
      "email",
      "username",
      "role",
      "is_email_verified",
      "created_at",
    ]
    


class AccountSerializer(serializers.ModelSerializer):
  class Meta:
    model = Account
    fields = [
      "id",
      "account_number",
      "account_type",
      "balance",
      "currency",
      "status",
      "created_at",
    ]
    
    read_only_fields =[
      "id",
      "account_number",
      "balance",
      "status",
      "created_at",
    ]
    
  def validate_account_type(self, value):
      request = self.context.get("request")
      if request and Account.objects.filter(user=request.user,account_type=value).exists():
          raise serializers.ValidationError("You already have an account of this type")

      return value
    
    

class BeneficiarySerializer(serializers.ModelSerializer):
  class Meta:
    model = Beneficiary
    fields = [
      "id",
      "beneficiary",
      "nickname",
      "is_active",
      "created_at",
    ]
    
    read_only_fields =[
      "id",
      "is_active",
      "created_at",
    ]
  
  def validate_beneficiary(self, value):
    request = self.context.get("request")
    if request and Beneficiary.objects.filter(user=request.user,beneficiary=value).exists():
        raise serializers.ValidationError("This beneficiary has already been added")
    return value
    
    
class TransactionSerializer(serializers.ModelSerializer):
  idempotency_key = serializers.UUIDField(write_only=True)
  
  class Meta:
    model = Transaction
    fields = [
      'id',
      'sender_account',
      'receiver_account',
      'amount',
      'transaction_type',
      'status',
      'reference',
      'created_at',
      'updated_at',
      'idempotency_key',
    ]
    read_only_fields = [
      'id',
      'transaction_type',
      'status',
      'reference',
      'created_at',
      'updated_at',
    ]
    
  def create(self, validated_data):
    validated_data.pop('idempotency_key')
    return Transaction.objects.create(**validated_data)
  
class TransactionDisputeSerializer(serializers.ModelSerializer):
  class Meta:
    model = TransactionDisputes
    fields =[
      'id',
      'transaction',
      'reason',
      'status',
      'created_at',
      'updated_at',
    ]
    read_only_fields = [
      'id',
      'status',
      'created_at',
      'updated_at',
    ]