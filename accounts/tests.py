from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken
from . models import Account, Transaction, TransactionDisputes, AuditLog
from decimal import Decimal
from django.core import mail






User = get_user_model()

class UserRegistrationTest(APITestCase):
  def test_user_registration(self):
    data = {
      "email": "test@example.com",
      "username": "testuser",
      "first_name": "Test",
      "last_name": "User",
      "phone_number": "9999999999",
      "password": "TestPassword123",
      "confirm_password": "TestPassword123",
    }
    response = self.client.post(reverse('register'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    self.assertTrue(User.objects.filter(email='test@example.com').exists())
    
  def test_registration_with_mismatched_passwords(self):
    data = {
      "email": "mismatch@example.com",
      "username": "mismatchuser",
      "first_name": "Test",
      "last_name": "User",
      "phone_number": "9999999998",
      "password": "TestPassword123",
      "confirm_password": "DifferentPassword123",
    }
    response = self.client.post(reverse('register'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.assertFalse(User.objects.filter(email='mismatch@example.com').exists())
  
  def test_registration_with_existing_email(self):
    User.objects.create(
      email ="existing@example.com",
      username ="existinguser",
      phone_number ="1234567890",
      password ="TestPassword123"
    )
    data = {
      "email": "existing@example.com",
      "username": "newuser",
      "first_name": "New",
      "last_name": "User",
      "phone_number": "9876543210",
      "password": "TestPassword123",
      "confirm_password": "TestPassword123",
    }
    response = self.client.post(reverse("register"), data, format="json")
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
      
    







    
class UserLoginTest(APITestCase):
  def setUp(self):
    User.objects.create_user(
      email="login@example.com",
      username="loginuser",
      phone_number="8888888888",
      password="TestPassword123"
    )
  
  def test_user_login(self):
    data = {
      "email": "login@example.com",
      "password": "TestPassword123",
    }
    response = self.client.post(reverse('login'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.assertIn("access", response.data)
    self.assertIn("refresh", response.data)
    
  def test_refresh_token_returns_new_access_token(self):
    refresh = RefreshToken.for_user(
      User.objects.get(email = 'login@example.com')
    )
    response = self.client.post(reverse('token-refresh'), {'refresh':str(refresh)}, format='json')
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.assertIn("access", response.data)
    
  def test_login_with_wrong_password_is_rejected(self):
    data = {
      "email":"login@example.com",
      "password":"WrongPassword123"
    }
    response = self.client.post(reverse('login'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    self.assertNotIn("access", response.data)
    














    
class AccountCreationTest(APITestCase):
  def setUp(self):
    self.user = User.objects.create(
      email="login@example.com",
      username="loginuser",
      phone_number="8888888888",
      password="TestPassword123"
    )
    refresh = RefreshToken.for_user(self.user)
    self.access_token = str(refresh.access_token)
    self.client.credentials(HTTP_AUTHORIZATION =f"Bearer {self.access_token}")
  
  def test_account_creation(self):
    data = {
      "account_type":"SAVINGS"
    }
    
    response = self.client.post(reverse('account-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    self.assertEqual(response.data['account_type'], 'SAVINGS')
    
  def test_unauthenticated_user_cannot_access_accounts(self):
    self.client.credentials()
    response = self.client.get(reverse("account-list-create"))
    self.assertEqual(response.status_code,  status.HTTP_401_UNAUTHORIZED)
  
  def test_user_cannot_create_duplicate_account_type(self):
    Account.objects.create(
      user=self.user,
      account_number="888888888888",
      account_type="SAVINGS",
      balance=0
    )
    data = {
      "account_type" : "SAVINGS"
    }
    response = self.client.post(reverse('account-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)














    
class AccountAccessTest(APITestCase):
  def setUp(self):
    self.user1 = User.objects.create_user(
      email="user1@example.com",
      username="user1",
      phone_number="6666666666",
      password="TestPassword123"
    )
    self.user2 = User.objects.create_user(
      email="user2@example.com",
      username="user2",
      phone_number="5555555555",
      password="TestPassword123"
    )
    self.account =Account.objects.create(
      user = self.user2,
      account_number="123456789012",
      account_type="SAVINGS"
    )
    
    refresh = RefreshToken.for_user(self.user1)
    self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
  
  def test_user_cannot_access_other_users_account(self):  
    response = self.client.get(reverse('account-detail', kwargs={"pk":self.account.id}))
    self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
  
  def test_user_can_only_see_own_accounts(self):
    another_user = User.objects.create_user(
      email="another@example.com",
      username="anotheruser",
      phone_number="9876543210",
      password="TestPassword123"
    )
    user1_account = Account.objects.create(
        user=self.user1,
        account_number="111111111111",
        account_type="SAVINGS",
        balance=Decimal("1000.00")
    )  
    another_account = Account.objects.create(
      user=another_user,
      account_number="987654321098",
      account_type="CURRENT",
      balance=Decimal("5000.00")
    )
    response = self.client.get(reverse("account-list-create"))
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    returned_account_ids = [
      account["id"] for account in response.data["results"]
      ]
    self.assertIn(user1_account.id, returned_account_ids)
    self.assertNotIn(another_account.id, returned_account_ids)
    
    












    
class TransactionCreationTest(APITestCase):
  def setUp(self):
    self.user1 = User.objects.create(
      email="sender@example.com",
      username="sender",
      phone_number="6666666666",
      password="TestPassword123"
    )
    self.user2 = User.objects.create(
      email="receiver@example.com",
      username="receiver",
      phone_number="5555555555",
      password="TestPassword123"
    )
    self.sender_account = Account.objects.create(
      user=self.user1,
      account_number="111111111111",
      account_type="SAVINGS",
      balance=5000
    )
    self.receiver_account = Account.objects.create(
      user=self.user2,
      account_number="222222222222",
      account_type="SAVINGS",
      balance=1000
    )
    
    refresh = RefreshToken.for_user(self.user1)
    self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    
  def test_transaction_creation(self):
      data = {
        "sender_account": self.sender_account.id,
        "receiver_account": self.receiver_account.id,
        "amount": "1000.00",
        "idempotency_key": "11111111-1111-1111-1111-111111111111"
      }
      response = self.client.post(reverse('transaction-list-create'), data, format='json')
      self.assertEqual(response.status_code,status.HTTP_201_CREATED)
      self.assertEqual(response.data['status'],"COMPLETED")
      self.sender_account.refresh_from_db()
      self.receiver_account.refresh_from_db()
      self.assertEqual(self.sender_account.balance, Decimal("4000.00"))
      self.assertEqual(self.receiver_account.balance, Decimal("2000.00"))
  
  def test_duplicate_transaction_is_rejected(self):
    data = {
      "sender_account": self.sender_account.id,
      "receiver_account": self.receiver_account.id,
      "amount" : "1000.00",
      "idempotency_key" : "22222222-2222-2222-2222-222222222222"
    }
    
    first_response = self.client.post(reverse('transaction-list-create'), data , format='json')
    second_response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
    self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal("4000.00"))
    self.assertEqual(self.receiver_account.balance, Decimal("2000.00"))
    
  def test_insufficient_balance(self):
    data = {
      "sender_account":self.sender_account.id,
      "receiver_account":self.receiver_account.id,
      "amount":"6000.00",
      "idempotency_key": "33333333-3333-3333-3333-333333333333"
    }
    response = self.client.post(reverse('transaction-list-create'), data , format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal("5000.00"))
    self.assertEqual(self.receiver_account.balance, Decimal("1000.00"))
    
  def test_frozen_sender_account_cannot_transfer(self):
    self.sender_account.status = Account.Status.FROZEN
    self.sender_account.save()
    data = {
      "sender_account":self.sender_account.id,
      "receiver_account":self.receiver_account.id,
      "amount":"1000.00",
      "idempotency_key":"44444444-4444-4444-4444-444444444444"
    }
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal("5000.00"))
    self.assertEqual(self.receiver_account.balance, Decimal("1000.00"))
    
  def test_frozen_receiver_account_cannot_receive_transfer(self):
    self.receiver_account.status = Account.Status.FROZEN
    self.receiver_account.save()
    data = {
        "sender_account": self.sender_account.id,
        "receiver_account": self.receiver_account.id,
        "amount": "1000.00",
        "idempotency_key": "55555555-5555-5555-5555-555555555555"
    }
    response = self.client.post(reverse("transaction-list-create"),data,format="json")
    self.assertEqual(response.status_code,status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance,Decimal("5000.00"))
    self.assertEqual(self.receiver_account.balance,Decimal("1000.00"))
    
  def test_user_cannot_view_another_users_transactions(self):
      other_transaction = Transaction.objects.create(
        sender_account = self.receiver_account,
        receiver_account = self.sender_account,
        amount = "500.00",
        status = Transaction.TransactionStatus.COMPLETED
      )  
      
      response = self.client.get(reverse("transaction-list-create"))
      self.assertEqual(response.status_code, status.HTTP_200_OK)
      transaction_ids = [
        item['id'] for item in response.data['results']
      ]
      self.assertNotIn(other_transaction.id, transaction_ids)
      
      
  def test_zero_amount_transaction_is_rejected(self):
    data = {
      'sender_account': self.sender_account.id,
      'receiver_account': self.receiver_account.id,
      'amount': '0.00',
      'idempotency_key':'66666666-6666-6666-6666-666666666666'
    }
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal('5000.00'))
    self.assertEqual(self.receiver_account.balance, Decimal('1000.00'))
    
  def test_negative_amount_transaction_is_rejected(self): 
    data = {
          'sender_account': self.sender_account.id,
          'receiver_account': self.receiver_account.id,
          'amount': '-100.00',
          'idempotency_key':'77777777-7777-7777-7777-777777777777'
        }
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal('5000.00'))
    self.assertEqual(self.receiver_account.balance, Decimal('1000.00')) 
    
  def test_user_cannot_transfer_from_another_users_account(self):
    data = {
      'sender_account':self.receiver_account.id,
      'receiver_account':self.sender_account.id,
      'amount':'500.00',
      'idempotency_key': '88888888-8888-8888-8888-888888888888'
    }  
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal('5000.00'))
    self.assertEqual(self.receiver_account.balance, Decimal('1000.00')) 
    
  def test_transfer_to_same_account_is_rejected(self):
    data = {
          'sender_account':self.sender_account.id,
          'receiver_account':self.sender_account.id,
          'amount':'500.00',
          'idempotency_key': '99999999-9999-9999-9999-999999999999'
        }  
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal('5000.00'))
    
  def test_transaction_have_unique_references(self):
    transaction1 = Transaction.objects.create(
      sender_account = self.sender_account,
      receiver_account = self.receiver_account,
      amount = '100.00',
      status = Transaction.TransactionStatus.COMPLETED
    )
    transaction2 = Transaction.objects.create(
      sender_account = self.sender_account,
      receiver_account = self.receiver_account,
      amount = '200.00',
      status = Transaction.TransactionStatus.COMPLETED
    )  
    self.assertIsNotNone(transaction1.reference)
    self.assertIsNotNone(transaction2.reference)
    self.assertNotEqual(transaction1.reference, transaction2.reference)
    
  def test_received_transaction_not_in_sender_transaction_list(self):
    received_transaction = Transaction.objects.create(
      sender_account = self.receiver_account,
      receiver_account = self.sender_account,
      amount = '100.00',
      status = Transaction.TransactionStatus.COMPLETED
    )  
    response = self.client.get(reverse('transaction-list-create'))
    transaction_ids = [item['id'] for item in response.data['results']]
    self.assertNotIn(received_transaction.id, transaction_ids)
    
  def test_unauthenticated_user_cannot_create_transaction(self):
    self.client.credentials()
    data = {
      "sender_account": self.sender_account.id,
      "receiver_account": self.receiver_account.id,
      "amount": "100.00",
      "idempotency_key": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    }
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
  def test_successful_transaction_sends_email(self):
    data = {
      "sender_account": self.sender_account.id,
      "receiver_account": self.receiver_account.id,
      "amount": "100.00",
      "idempotency_key": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    }
    
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code , status.HTTP_201_CREATED)
    self.assertGreaterEqual(len(mail.outbox), 1)
    
  def test_low_balance_email_is_sent_after_transaction(self):
    self.sender_account.balance = Decimal('1500.00')
    self.sender_account.save()
    data = {
      "sender_account" : self.sender_account.id,
      "receiver_account" : self.receiver_account.id,
      "amount" : "600.00",
      "idempotency_key" : "cccccccc-cccc-cccc-cccc-cccccccccccc"      
    }
    response = self.client.post(reverse('transaction-list-create'), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    self.sender_account.refresh_from_db()
    low_balance_emails = [
      email for email in mail.outbox
      if email.subject == 'SecurePay - Low Balance Alert'
    ]
    self.assertEqual(len(low_balance_emails), 1)
    self.assertIn('₹900', low_balance_emails[0].body)
    self.assertEqual(low_balance_emails[0].to,[self.sender_account.user.email] )
    
  def test_closed_sender_account_cannot_transfer(self):
    self.sender_account.status = Account.Status.CLOSED
    self.sender_account.save()
    data = {
      "sender_account": self.sender_account.id,
      "receiver_account": self.receiver_account.id,
      "amount": "100.00",
      "idempotency_key": "dddddddd-dddd-dddd-dddd-dddddddddddd"
    }

    response = self.client.post(reverse("transaction-list-create"),data,format="json")
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal("5000.00"))
    self.assertEqual(self.receiver_account.balance, Decimal("1000.00"))


  def test_closed_receiver_account_cannot_receive_transfer(self):
    self.receiver_account.status = Account.Status.CLOSED
    self.receiver_account.save()

    data = {
      "sender_account": self.sender_account.id,
      "receiver_account": self.receiver_account.id,
      "amount": "100.00",
      "idempotency_key": "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
    }

    response = self.client.post(reverse("transaction-list-create"), data, format="json")

    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.sender_account.refresh_from_db()
    self.receiver_account.refresh_from_db()
    self.assertEqual(self.sender_account.balance, Decimal("5000.00"))
    self.assertEqual(self.receiver_account.balance, Decimal("1000.00"))
  
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
class TransactionDisputeTest(APITestCase):
  def setUp(self):
    self.sender = User.objects.create_user(
      email = "dispute@example.com",
      username = "disputeuser",
      phone_number ="3333333333",
      password = "TestPassword123"
    )
    self.receiver = User.objects.create_user(
      email = "receiver2@example.com",
      username = "receiver2",
      phone_number = "2222222222",
      password = "TestPassword123"
    )
    self.sender_account = Account.objects.create(
      user = self.sender,
      account_number = "333333333333",
      account_type = "SAVINGS",
      balance = "4000.00"
    )
    self.receiver_account = Account.objects.create(
      user = self.receiver,
      account_number = "444444444444",
      account_type = "SAVINGS",
      balance = "2000.00"
    )
    self.transaction = Transaction.objects.create(
      sender_account = self.sender_account,
      receiver_account = self.receiver_account,
      amount = "1000.00",
      status = Transaction.TransactionStatus.COMPLETED
    )
    refresh = RefreshToken.for_user(self.sender)
    self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
  
  def test_customer_can_dispute_completed_transaction(self):
    data = {
      "transaction":self.transaction.id,
      "reason":"Amount deducted but payment not received"
    }
    response = self.client.post(reverse("transaction-dispute"), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
  def test_cannot_dispute_pending_transaction(self):
    self.transaction.status = Transaction.TransactionStatus.PENDING
    self.transaction.save()
    data ={
      "transaction":self.transaction.id,
      "reason": "Payment issue"
    }
    response = self.client.post(reverse("transaction-dispute"), data, format="json")
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_customer_cannot_dispute_another_users_transaction(self):
    other_transaction = Transaction.objects.create(
      sender_account = self.receiver_account,
      receiver_account = self.sender_account,
      amount = '500.00',
      status = Transaction.TransactionStatus.COMPLETED     
    )
    data = {
      "transaction":other_transaction.id,
      "reason" : "I want to dispute this transaction"
    }
    response = self.client.post(reverse("transaction-dispute"), data, format="json")
    self.assertEqual(response.status_code,status.HTTP_400_BAD_REQUEST)
  
    
    
    
    
    
    

class BeneficiaryTest(APITestCase):

  def setUp(self):
    self.sender = User.objects.create_user(
      email="beneficiary_sender@example.com",
      username="beneficiary_sender",
      phone_number="1111111111",
      password="TestPassword123"
      )
    self.receiver = User.objects.create_user(
      email="beneficiary_receiver@example.com",
      username="beneficiary_receiver",
      phone_number="2222222222",
      password="TestPassword123"
    )
    refresh = RefreshToken.for_user(self.sender)
    self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    
  def test_duplicate_beneficiary_is_rejected(self):
    data = {
      "beneficiary": self.receiver.id,
      "nickname": "Rahul"
    }
    first_response = self.client.post(reverse("beneficiary-list-create"),data, format="json")
    second_response = self.client.post(reverse("beneficiary-list-create"),data, format="json")
    self.assertEqual(first_response.status_code,status.HTTP_201_CREATED )
    self.assertEqual(second_response.status_code,status.HTTP_400_BAD_REQUEST)

  def test_user_cannot_add_themselves_as_beneficiary(self):
    data ={
      "beneficiary":self.sender.id,
      "nickname":'Myself',
    }
    response = self.client.post(reverse("beneficiary-list-create"), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_invalid_beneficiary_user_is_rejected(self):
    data ={
      "beneficiary":9999,
      "nickname":'Invalid User'
    }
    response = self.client.post(reverse("beneficiary-list-create"), data, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

 
 
 
 
 
 
 
 
 
 
    
class AdminPermissionTest(APITestCase):
  def setUp(self):
    self.user = User.objects.create_user(
      email="customer@example.com",
      username="customer",
      phone_number="4444444444",
      password="TestPassword123"
    )
    refresh = RefreshToken.for_user(self.user)
    self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    
  def test_customer_cannot_access_admin_user(self):
    response = self.client.post(reverse('admin-user-list'), format='json')
    self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
  def test_customer_cannot_access_admin_accounts_transactions_or_disputes(self):
    admin_urls = [
      reverse("admin-account-list"),
      reverse("admin-transaction-list"),
      reverse("admin-dispute-list"),
    ]
    for url in admin_urls:
      with self.subTest(url=url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)  
    
    
    
class AdminAccountStatusTest(APITestCase):
  def setUp(self):
    self.admin = User.objects.create_user(
      email="statusadmin@example.com",
      username="statusadmin",
      phone_number="9000000001",
      password="TestPassword123",
      role="ADMIN",
      is_staff=True
    )

    self.customer = User.objects.create_user(
      email="statuscustomer@example.com",
      username="statuscustomer",
      phone_number="9000000002",
      password="TestPassword123"
    )

    self.account = Account.objects.create(
      user=self.customer,
      account_number="123456789012",
      account_type="CURRENT",
      balance="5000.00"
    )
    refresh = RefreshToken.for_user(self.admin)
    self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
  
  def test_admin_can_freeze_and_unfreeze_account(self):
    url = reverse('admin-account-status', kwargs={'pk':self.account.id})
    response1 = self.client.put(url, {"status":"FROZEN"}, format='json')
    self.assertEqual(response1.status_code, status.HTTP_200_OK)
    self.account.refresh_from_db()
    self.assertEqual(self.account.status, "FROZEN")
    
    response2 = self.client.put(url, {"status":"ACTIVE"}, format='json')
    self.assertEqual(response2.status_code, status.HTTP_200_OK)
    self.account.refresh_from_db()
    self.assertEqual(self.account.status, "ACTIVE")
  
  def test_admin_cannot_set_invalid_account_status(self):
    url = reverse('admin-account-status', kwargs={'pk':self.account.id})
    original_status = self.account.status
    response = self.client.put(url, {"status":"INVALID"}, format='json')
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    self.account.refresh_from_db()
    self.assertEqual(self.account.status, original_status)
  
  def test_admin_can_access_accounts_transactions_and_disputes(self):
    admin_urls = [
      reverse("admin-account-list"),
      reverse("admin-transaction-list"),
      reverse("admin-dispute-list"),
    ]
    for url in admin_urls:
      with self.subTest(url=url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        
  def test_customer_cannot_change_account_status(self):
    refresh = RefreshToken.for_user(self.customer)
    self.client.credentials(HTTP_AUTHORIZATION = f'Bearer {refresh.access_token}')
    url = reverse('admin-account-status', kwargs={'pk':self.account.id})
    response = self.client.put(url, {"status":"FROZEN"}, format='json')
    self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    self.account.refresh_from_db()
    self.assertEqual(self.account.status, "ACTIVE")
    
  def test_admin_account_status_change_creates_audit_log(self):
    url = reverse('admin-account-status', kwargs={'pk':self.account.id})
    logs_before = AuditLog.objects.count()
    response = self.client.put(url,{'status':'FROZEN'}, format='json') 
    self.assertEqual(response.status_code,status.HTTP_200_OK)
    self.assertEqual(AuditLog.objects.count(),logs_before+1)
    audit_log = AuditLog.objects.latest('created_at')
    self.assertEqual(audit_log.user, self.admin)
    self.assertEqual(audit_log.action, 'ACCOUNT_STATUS_CHANGED')
    self.assertIn(self.account.account_number,audit_log.description)
    self.account.refresh_from_db()
    self.assertIn(self.account.status, audit_log.description)
    
  
  
    
    
    
class AdminDisputeResolutionTest(APITestCase):
  def setUp(self):
    self.admin =User.objects.create_user(
      email = "admin@example.com",
      username = "adminuser",
      phone_number = "7777777777",
      password = "AdminPassword123",
      role = "ADMIN",
      is_staff = True,          
    )
    self.sender = User.objects.create_user(
      email = "sender@example.com",
      username ="senderuser",
      phone_number ="6666666666",
      password ="TestPassword123"
    )    
    self.receiver = User.objects.create_user(
      email ="receiver@example.com",
      username ="receiveruser",
      phone_number ="5555555555",
      password ="TestPassword123"
    )
    self.sender_account=Account.objects.create(
      user = self.sender,
      account_number = "123456789001",
      account_type = "SAVINGS",
      balance = "4000.00"
    )
    self.receiver_account = Account.objects.create(
      user = self.receiver,
      account_number = "123456789002",
      account_type ="SAVINGS",
      balance ="2000.00"
    )
    self.transaction = Transaction.objects.create(
      sender_account = self.sender_account,
      receiver_account = self.receiver_account,
      amount = "500.00",
      status = Transaction.TransactionStatus.COMPLETED
    )
    self.dispute = TransactionDisputes.objects.create(
      transaction = self.transaction,
      reason = "Payment issue"
    )
    refresh = RefreshToken.for_user(self.admin)
    self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    
  def test_admin_can_resolve_dispute(self):
    response = self.client.put(reverse('admin-dispute-status', kwargs={'pk':self.dispute.id}), {"status":"RESOLVED"}, format='json')
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.dispute.refresh_from_db()
    self.assertEqual(self.dispute.status, 'RESOLVED')
    
  def test_admin_can_reject_dispute(self):
    response = self.client.put(reverse('admin-dispute-status', kwargs={'pk':self.dispute.id}), {"status":"REJECTED"}, format='json')
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.dispute.refresh_from_db()
    self.assertEqual(self.dispute.status, 'REJECTED')
    
    




    
class ProfileAPITest(APITestCase):
  def setUp(self):
    self.user = User.objects.create_user(
      email="profile@example.com",
      username="profileuser",
      phone_number="1234567890",
      password="TestPassword123",
      first_name="Profile",
      last_name="User"
    )
    refresh = RefreshToken.for_user(self.user)
    self.client.credentials(HTTP_AUTHORIZATION = f'Bearer {refresh.access_token}')
  def test_user_can_retrieve_own_profile(self):
    response = self.client.get(reverse('profile'))
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.assertEqual(response.data["email"], self.user.email)
    self.assertEqual(response.data["first_name"], "Profile")
    self.assertEqual(response.data["last_name"], "User")
    
  def test_user_can_update_own_profile(self):
    data = {
        "first_name": "Updated",
        "last_name": "Profile"
    }
    response = self.client.patch(reverse("profile"),data,format="json")
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.assertEqual(response.data["first_name"], "Updated")
    self.assertEqual(response.data["last_name"], "Profile")
    self.user.refresh_from_db()
    self.assertEqual(self.user.first_name, "Updated")
    self.assertEqual(self.user.last_name, "Profile")

  