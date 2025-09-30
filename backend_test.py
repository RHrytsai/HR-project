#!/usr/bin/env python3
"""
Comprehensive Backend API Tests for Actor Catalog
Tests all CRUD operations, file uploads, and error handling
"""

import requests
import json
import os
import tempfile
from PIL import Image
import io
import uuid

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('REACT_APP_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except:
        pass
    return "http://localhost:8001"

BASE_URL = get_backend_url()
API_URL = f"{BASE_URL}/api"

print(f"Testing Actor Catalog API at: {API_URL}")

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def success(self, test_name):
        print(f"✅ {test_name}")
        self.passed += 1
    
    def failure(self, test_name, error):
        print(f"❌ {test_name}: {error}")
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
    
    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY: {self.passed}/{total} passed")
        if self.errors:
            print(f"\nFAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*60}")

def create_test_image(filename="test_actor.jpg", format="JPEG"):
    """Create a test image file"""
    img = Image.new('RGB', (200, 200), color='red')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format=format)
    img_bytes.seek(0)
    return img_bytes

def create_invalid_file(filename="test.txt"):
    """Create a non-image file for testing"""
    return io.BytesIO(b"This is not an image file")

def test_api_connection(results):
    """Test basic API connection"""
    try:
        response = requests.get(f"{BASE_URL}/", timeout=10)
        if response.status_code == 200:
            results.success("API Connection")
            return True
        else:
            results.failure("API Connection", f"Status code: {response.status_code}")
            return False
    except Exception as e:
        results.failure("API Connection", str(e))
        return False

def test_get_empty_actors_list(results):
    """Test GET /api/actors - should return empty array initially"""
    try:
        response = requests.get(f"{API_URL}/actors", timeout=10)
        if response.status_code == 200:
            actors = response.json()
            if isinstance(actors, list):
                results.success(f"GET /api/actors (returned {len(actors)} actors)")
                return actors
            else:
                results.failure("GET /api/actors", "Response is not a list")
                return []
        else:
            results.failure("GET /api/actors", f"Status code: {response.status_code}, Response: {response.text}")
            return []
    except Exception as e:
        results.failure("GET /api/actors", str(e))
        return []

def test_create_actor_without_photo(results):
    """Test POST /api/actors without photo"""
    try:
        data = {
            'name': 'Leonardo DiCaprio',
            'description': 'American actor and film producer known for his work in biographical and period films.'
        }
        
        response = requests.post(f"{API_URL}/actors", data=data, timeout=10)
        if response.status_code == 200:
            actor = response.json()
            if 'id' in actor and 'name' in actor and actor['name'] == data['name']:
                results.success("POST /api/actors (without photo)")
                return actor
            else:
                results.failure("POST /api/actors (without photo)", f"Invalid response structure: {actor}")
                return None
        else:
            results.failure("POST /api/actors (without photo)", f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        results.failure("POST /api/actors (without photo)", str(e))
        return None

def test_create_actor_with_photo(results):
    """Test POST /api/actors with photo"""
    try:
        data = {
            'name': 'Margot Robbie',
            'description': 'Australian actress and producer known for her roles in both blockbuster and independent films.'
        }
        
        # Create test image
        test_image = create_test_image()
        files = {'photo': ('margot_robbie.jpg', test_image, 'image/jpeg')}
        
        response = requests.post(f"{API_URL}/actors", data=data, files=files, timeout=10)
        if response.status_code == 200:
            actor = response.json()
            if ('id' in actor and 'name' in actor and actor['name'] == data['name'] 
                and 'photo_url' in actor and actor['photo_url']):
                results.success("POST /api/actors (with photo)")
                return actor
            else:
                results.failure("POST /api/actors (with photo)", f"Invalid response structure: {actor}")
                return None
        else:
            results.failure("POST /api/actors (with photo)", f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        results.failure("POST /api/actors (with photo)", str(e))
        return None

def test_create_actor_invalid_file(results):
    """Test POST /api/actors with invalid file type"""
    try:
        data = {
            'name': 'Test Actor',
            'description': 'Test description'
        }
        
        # Create invalid file
        invalid_file = create_invalid_file()
        files = {'photo': ('test.txt', invalid_file, 'text/plain')}
        
        response = requests.post(f"{API_URL}/actors", data=data, files=files, timeout=10)
        if response.status_code == 400:
            results.success("POST /api/actors (invalid file rejection)")
            return True
        else:
            results.failure("POST /api/actors (invalid file rejection)", 
                          f"Expected 400, got {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.failure("POST /api/actors (invalid file rejection)", str(e))
        return False

def test_get_single_actor(results, actor_id):
    """Test GET /api/actors/{id}"""
    try:
        response = requests.get(f"{API_URL}/actors/{actor_id}", timeout=10)
        if response.status_code == 200:
            actor = response.json()
            if 'id' in actor and actor['id'] == actor_id:
                results.success(f"GET /api/actors/{actor_id}")
                return actor
            else:
                results.failure(f"GET /api/actors/{actor_id}", f"Invalid response: {actor}")
                return None
        else:
            results.failure(f"GET /api/actors/{actor_id}", f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        results.failure(f"GET /api/actors/{actor_id}", str(e))
        return None

def test_get_nonexistent_actor(results):
    """Test GET /api/actors/{id} with non-existent ID"""
    try:
        fake_id = str(uuid.uuid4())
        response = requests.get(f"{API_URL}/actors/{fake_id}", timeout=10)
        if response.status_code == 404:
            results.success("GET /api/actors/{nonexistent_id} (404 handling)")
            return True
        else:
            results.failure("GET /api/actors/{nonexistent_id} (404 handling)", 
                          f"Expected 404, got {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.failure("GET /api/actors/{nonexistent_id} (404 handling)", str(e))
        return False

def test_update_actor(results, actor_id):
    """Test PUT /api/actors/{id}"""
    try:
        data = {
            'name': 'Leonardo DiCaprio (Updated)',
            'description': 'Updated description: Academy Award-winning actor known for Titanic, Inception, and The Revenant.'
        }
        
        response = requests.put(f"{API_URL}/actors/{actor_id}", data=data, timeout=10)
        if response.status_code == 200:
            actor = response.json()
            if ('id' in actor and actor['id'] == actor_id 
                and actor['name'] == data['name'] and actor['description'] == data['description']):
                results.success(f"PUT /api/actors/{actor_id}")
                return actor
            else:
                results.failure(f"PUT /api/actors/{actor_id}", f"Update not reflected: {actor}")
                return None
        else:
            results.failure(f"PUT /api/actors/{actor_id}", f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        results.failure(f"PUT /api/actors/{actor_id}", str(e))
        return None

def test_update_actor_with_photo(results, actor_id):
    """Test PUT /api/actors/{id} with new photo"""
    try:
        data = {
            'name': 'Margot Robbie (Updated)',
            'description': 'Updated: Australian actress, producer, and Academy Award nominee.'
        }
        
        # Create new test image
        test_image = create_test_image()
        files = {'photo': ('updated_photo.jpg', test_image, 'image/jpeg')}
        
        response = requests.put(f"{API_URL}/actors/{actor_id}", data=data, files=files, timeout=10)
        if response.status_code == 200:
            actor = response.json()
            if ('id' in actor and actor['id'] == actor_id 
                and actor['name'] == data['name'] and 'photo_url' in actor):
                results.success(f"PUT /api/actors/{actor_id} (with photo)")
                return actor
            else:
                results.failure(f"PUT /api/actors/{actor_id} (with photo)", f"Update not reflected: {actor}")
                return None
        else:
            results.failure(f"PUT /api/actors/{actor_id} (with photo)", f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        results.failure(f"PUT /api/actors/{actor_id} (with photo)", str(e))
        return None

def test_update_nonexistent_actor(results):
    """Test PUT /api/actors/{id} with non-existent ID"""
    try:
        fake_id = str(uuid.uuid4())
        data = {'name': 'Test', 'description': 'Test'}
        
        response = requests.put(f"{API_URL}/actors/{fake_id}", data=data, timeout=10)
        if response.status_code == 404:
            results.success("PUT /api/actors/{nonexistent_id} (404 handling)")
            return True
        else:
            results.failure("PUT /api/actors/{nonexistent_id} (404 handling)", 
                          f"Expected 404, got {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.failure("PUT /api/actors/{nonexistent_id} (404 handling)", str(e))
        return False

def test_delete_actor(results, actor_id):
    """Test DELETE /api/actors/{id}"""
    try:
        response = requests.delete(f"{API_URL}/actors/{actor_id}", timeout=10)
        if response.status_code == 200:
            # Verify actor is actually deleted
            get_response = requests.get(f"{API_URL}/actors/{actor_id}", timeout=10)
            if get_response.status_code == 404:
                results.success(f"DELETE /api/actors/{actor_id}")
                return True
            else:
                results.failure(f"DELETE /api/actors/{actor_id}", "Actor still exists after deletion")
                return False
        else:
            results.failure(f"DELETE /api/actors/{actor_id}", f"Status code: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        results.failure(f"DELETE /api/actors/{actor_id}", str(e))
        return False

def test_delete_nonexistent_actor(results):
    """Test DELETE /api/actors/{id} with non-existent ID"""
    try:
        fake_id = str(uuid.uuid4())
        response = requests.delete(f"{API_URL}/actors/{fake_id}", timeout=10)
        if response.status_code == 404:
            results.success("DELETE /api/actors/{nonexistent_id} (404 handling)")
            return True
        else:
            results.failure("DELETE /api/actors/{nonexistent_id} (404 handling)", 
                          f"Expected 404, got {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.failure("DELETE /api/actors/{nonexistent_id} (404 handling)", str(e))
        return False

def main():
    """Run all backend tests"""
    results = TestResults()
    
    print("Starting Actor Catalog Backend API Tests...")
    print(f"Backend URL: {BASE_URL}")
    print(f"API URL: {API_URL}")
    print("="*60)
    
    # Test API connection
    if not test_api_connection(results):
        print("❌ Cannot connect to API. Stopping tests.")
        results.summary()
        return
    
    # Test initial empty state
    initial_actors = test_get_empty_actors_list(results)
    
    # Test creating actors
    actor_without_photo = test_create_actor_without_photo(results)
    actor_with_photo = test_create_actor_with_photo(results)
    
    # Test invalid file upload
    test_create_actor_invalid_file(results)
    
    # Test getting single actors
    if actor_without_photo:
        test_get_single_actor(results, actor_without_photo['id'])
    if actor_with_photo:
        test_get_single_actor(results, actor_with_photo['id'])
    
    # Test 404 handling
    test_get_nonexistent_actor(results)
    
    # Test updating actors
    if actor_without_photo:
        test_update_actor(results, actor_without_photo['id'])
    if actor_with_photo:
        test_update_actor_with_photo(results, actor_with_photo['id'])
    
    # Test update 404 handling
    test_update_nonexistent_actor(results)
    
    # Test deleting actors
    if actor_without_photo:
        test_delete_actor(results, actor_without_photo['id'])
    if actor_with_photo:
        test_delete_actor(results, actor_with_photo['id'])
    
    # Test delete 404 handling
    test_delete_nonexistent_actor(results)
    
    # Final verification - should be empty again
    final_actors = test_get_empty_actors_list(results)
    
    # Print summary
    results.summary()
    
    return results.failed == 0

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)