from django.urls import path
from .views import (RegisterView, ProfileView, AccountListCreateView, AccountDetailView, BeneficiaryListCreate, TransactionListCreate, 
                    AdminUserListView, AdminAccountListView, AdminAccountStatusView, AdminTransactionListView, TransactionDisputeListCreateView,
                    AdminDisputeListView, AdminDisputeStatusView)

from rest_framework_simplejwt.views import (TokenObtainPairView, TokenRefreshView,)


urlpatterns = [
    path("register/",RegisterView.as_view(),name="register"),
    path("login/", TokenObtainPairView.as_view(),name="login"),
    path("token/refresh/", TokenRefreshView.as_view(),name="token-refresh"),
    path("profile/", ProfileView.as_view(), name="profile"),
    
    path("",AccountListCreateView.as_view(),name="account-list-create"),
    path("<int:pk>/",AccountDetailView.as_view(), name="account-detail"),
    
    path("beneficiaries/", BeneficiaryListCreate.as_view(),name="beneficiary-list-create"),
    
    path("transactions/", TransactionListCreate.as_view(), name="transaction-list-create"),
    
    path("admin/users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("admin/accounts/", AdminAccountListView.as_view(), name="admin-account-list"),
    path("admin/accounts/<int:pk>/status/", AdminAccountStatusView.as_view(), name="admin-account-status"),
    path("admin/transactions/", AdminTransactionListView.as_view(), name ="admin-transaction-list" ),
    
    path("disputes/", TransactionDisputeListCreateView.as_view(), name="transaction-dispute"),
    path("admin/disputes/", AdminDisputeListView.as_view(), name="admin-dispute-list"),
    path("admin/disputes/<int:pk>/status/",AdminDisputeStatusView.as_view(), name="admin-dispute-status"),
    
]