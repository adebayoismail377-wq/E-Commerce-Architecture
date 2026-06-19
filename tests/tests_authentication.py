# tests/test_authentication.py

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserAddress

User = get_user_model()


@pytest.mark.django_db
class TestUserRegistration:
    """Test user registration endpoint."""
    
    def setup_method(self):
        """Setup test client."""
        self.client = APIClient()
        self.register_url = '/api/auth/register/'
    
    def test_successful_registration(self):
        """Test successful user registration."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'TestPassword123!',
            'password2': 'TestPassword123!',
        }
        
        response = self.client.post(self.register_url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert response.data['user']['email'] == 'test@example.com'
        assert User.objects.filter(username='testuser').exists()
    
    def test_registration_missing_required_fields(self):
        """Test registration with missing required fields."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            # Missing first_name, last_name, password
        }
        
        response = self.client.post(self.register_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not User.objects.filter(username='testuser').exists()
    
    def test_registration_password_mismatch(self):
        """Test registration with mismatched passwords."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'TestPassword123!',
            'password2': 'DifferentPassword123!',
        }
        
        response = self.client.post(self.register_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not User.objects.filter(username='testuser').exists()
    
    def test_registration_weak_password(self):
        """Test registration with weak password."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': '123',  # Too weak
            'password2': '123',
        }
        
        response = self.client.post(self.register_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_registration_duplicate_email(self):
        """Test registration with duplicate email."""
        # Create first user
        User.objects.create_user(
            username='existinguser',
            email='test@example.com',
            password='TestPassword123!'
        )
        
        # Try to register with same email
        data = {
            'username': 'newuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'TestPassword123!',
            'password2': 'TestPassword123!',
        }
        
        response = self.client.post(self.register_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserLogin:
    """Test user login endpoint."""
    
    def setup_method(self):
        """Setup test client and user."""
        self.client = APIClient()
        self.login_url = '/api/auth/login/'
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPassword123!',
            first_name='Test',
            last_name='User'
        )
    
    def test_successful_login(self):
        """Test successful login."""
        data = {
            'email': 'test@example.com',
            'password': 'TestPassword123!',
        }
        
        response = self.client.post(self.login_url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert response.data['user']['email'] == 'test@example.com'
    
    def test_login_invalid_email(self):
        """Test login with invalid email."""
        data = {
            'email': 'nonexistent@example.com',
            'password': 'TestPassword123!',
        }
        
        response = self.client.post(self.login_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_invalid_password(self):
        """Test login with invalid password."""
        data = {
            'email': 'test@example.com',
            'password': 'WrongPassword123!',
        }
        
        response = self.client.post(self.login_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_missing_fields(self):
        """Test login with missing fields."""
        data = {
            'email': 'test@example.com',
            # Missing password
        }
        
        response = self.client.post(self.login_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserProfile:
    """Test user profile endpoints."""
    
    def setup_method(self):
        """Setup test client and user."""
        self.client = APIClient()
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPassword123!',
            first_name='Test',
            last_name='User',
            phone_number='+1234567890'
        )
        
        self.client.force_authenticate(user=self.user)
        self.profile_url = '/api/auth/profile/me/'
    
    def test_get_profile(self):
        """Test getting user profile."""
        response = self.client.get(self.profile_url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == 'test@example.com'
        assert response.data['first_name'] == 'Test'
    
    def test_update_profile(self):
        """Test updating user profile."""
        data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'bio': 'This is my bio'
        }
        
        response = self.client.put(self.profile_url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['first_name'] == 'Updated'
        assert response.data['bio'] == 'This is my bio'
    
    def test_unauthorized_profile_access(self):
        """Test accessing profile without authentication."""
        client = APIClient()
        response = client.get(self.profile_url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestChangePassword:
    """Test password change endpoint."""
    
    def setup_method(self):
        """Setup test client and user."""
        self.client = APIClient()
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='OldPassword123!',
            first_name='Test',
            last_name='User'
        )
        
        self.client.force_authenticate(user=self.user)
        self.change_password_url = '/api/auth/profile/change_password/'
    
    def test_successful_password_change(self):
        """Test successful password change."""
        data = {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword123!',
            'new_password2': 'NewPassword123!',
        }
        
        response = self.client.post(self.change_password_url, data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Try logging in with new password
        self.user.refresh_from_db()
        assert self.user.check_password('NewPassword123!')
    
    def test_wrong_old_password(self):
        """Test password change with wrong old password."""
        data = {
            'old_password': 'WrongPassword123!',
            'new_password': 'NewPassword123!',
            'new_password2': 'NewPassword123!',
        }
        
        response = self.client.post(self.change_password_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_new_passwords_mismatch(self):
        """Test password change with mismatched new passwords."""
        data = {
            'old_password': 'OldPassword123!',
            'new_password': 'NewPassword123!',
            'new_password2': 'DifferentPassword123!',
        }
        
        response = self.client.post(self.change_password_url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserAddress:
    """Test user address management endpoints."""
    
    def setup_method(self):
        """Setup test client and user."""
        self.client = APIClient()
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPassword123!',
            first_name='Test',
            last_name='User'
        )
        
        self.client.force_authenticate(user=self.user)
        self.addresses_url = '/api/auth/addresses/'
    
    def test_create_address(self):
        """Test creating a new address."""
        data = {
            'address_type': 'SHIPPING',
            'first_name': 'John',
            'last_name': 'Doe',
            'phone_number': '+1234567890',
            'street_address': '123 Main St',
            'city': 'New York',
            'state': 'NY',
            'zip_code': '10001',
            'country': 'USA',
            'is_default_shipping': True,
        }
        
        response = self.client.post(self.addresses_url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['address_type'] == 'SHIPPING'
        assert UserAddress.objects.filter(user=self.user).exists()
    
    def test_list_addresses(self):
        """Test listing user addresses."""
        # Create multiple addresses
        UserAddress.objects.create(
            user=self.user,
            address_type='SHIPPING',
            first_name='John',
            last_name='Doe',
            phone_number='+1234567890',
            street_address='123 Main St',
            city='New York',
            state='NY',
            zip_code='10001',
            country='USA',
        )
        
        response = self.client.get(self.addresses_url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
    
    def test_update_address(self):
        """Test updating an address."""
        address = UserAddress.objects.create(
            user=self.user,
            address_type='SHIPPING',
            first_name='John',
            last_name='Doe',
            phone_number='+1234567890',
            street_address='123 Main St',
            city='New York',
            state='NY',
            zip_code='10001',
            country='USA',
        )
        
        data = {'city': 'Los Angeles'}
        response = self.client.patch(f'{self.addresses_url}{address.id}/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['city'] == 'Los Angeles'
    
    def test_delete_address(self):
        """Test deleting an address."""
        address = UserAddress.objects.create(
            user=self.user,
            address_type='SHIPPING',
            first_name='John',
            last_name='Doe',
            phone_number='+1234567890',
            street_address='123 Main St',
            city='New York',
            state='NY',
            zip_code='10001',
            country='USA',
        )
        
        response = self.client.delete(f'{self.addresses_url}{address.id}/')
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not UserAddress.objects.filter(id=address.id).exists()
    
    def test_set_default_shipping(self):
        """Test setting address as default shipping."""
        address = UserAddress.objects.create(
            user=self.user,
            address_type='SHIPPING',
            first_name='John',
            last_name='Doe',
            phone_number='+1234567890',
            street_address='123 Main St',
            city='New York',
            state='NY',
            zip_code='10001',
            country='USA',
        )
        
        response = self.client.post(
            f'{self.addresses_url}{address.id}/set_default_shipping/'
        )
        
        assert response.status_code == status.HTTP_200_OK
        address.refresh_from_db()
        assert address.is_default_shipping is True
    
    def test_unauthorized_access_others_address(self):
        """Test accessing another user's address."""
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPassword123!'
        )
        
        address = UserAddress.objects.create(
            user=other_user,
            address_type='SHIPPING',
            first_name='John',
            last_name='Doe',
            phone_number='+1234567890',
            street_address='123 Main St',
            city='New York',
            state='NY',
            zip_code='10001',
            country='USA',
        )
        
        response = self.client.get(f'{self.addresses_url}{address.id}/')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
