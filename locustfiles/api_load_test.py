"""
API Load Testing Scenarios
Tests the FastAPI application with realistic user behavior
"""

from locust import HttpUser, task, between, events
from locust.env import Environment
import random
import json
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class APIUser(HttpUser):
    """
    Simulates a realistic API user making various requests.
    
    This models actual user behavior - logging in, browsing users,
    updating profiles, etc. Not just hammering one endpoint.
    """
    
    # Wait between requests (simulates real user thinking time)
    wait_time = between(1, 3)
    
    def on_start(self):
        """
        Called when a simulated user starts.
        Login here to get an auth token for subsequent requests.
        """
        self.token = None
        self.user_id = None
        self.login()
    
    def login(self):
        """Authenticate and get JWT token."""
        response = self.client.post(
            "/api/v1/auth/login",
            data={
                "username": "testuser",
                "password": "Test123!"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            name="/auth/login"
        )
        
        if response.status_code == 200:
            data = response.json()
            self.token = data.get("access_token")
            logger.info("User logged in successfully")
        else:
            logger.error(f"Login failed: {response.status_code}")
    
    def get_headers(self):
        """Get authorization headers for authenticated requests."""
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}
    
    @task(3)
    def get_current_user(self):
        """
        Get current user profile.
        Weight: 3 (common operation)
        """
        if not self.token:
            return
        
        self.client.get(
            "/api/v1/users/me",
            headers=self.get_headers(),
            name="/users/me"
        )
    
    @task(2)
    def list_users(self):
        """
        List all users with pagination.
        Weight: 2 (moderately common)
        """
        if not self.token:
            return
        
        skip = random.randint(0, 20)
        limit = random.choice([10, 20, 50])
        
        self.client.get(
            f"/api/v1/users/?skip={skip}&limit={limit}",
            headers=self.get_headers(),
            name="/users/ (paginated)"
        )
    
    @task(1)
    def update_profile(self):
        """
        Update user profile.
        Weight: 1 (less frequent)
        """
        if not self.token:
            return
        
        payload = {
            "full_name": f"Test User {random.randint(1, 1000)}"
        }
        
        self.client.put(
            "/api/v1/users/me",
            json=payload,
            headers=self.get_headers(),
            name="/users/me (update)"
        )
    
    @task(1)
    def get_user_count(self):
        """
        Get total user count.
        Weight: 1 (less frequent)
        """
        if not self.token:
            return
        
        self.client.get(
            "/api/v1/users/count",
            headers=self.get_headers(),
            name="/users/count"
        )
    
    @task(4)
    def health_check(self):
        """
        Health check endpoint.
        Weight: 4 (very common - monitoring hits this frequently)
        """
        self.client.get("/health", name="/health")


class SpikeTestUser(HttpUser):
    """
    Spike test scenario - sudden burst of traffic.
    
    This tests how the API handles sudden load increases,
    like when a feature goes viral or gets featured.
    """
    
    wait_time = between(0.1, 0.5)  # Much shorter wait (aggressive)
    
    def on_start(self):
        """Quick login for spike test."""
        response = self.client.post(
            "/api/v1/auth/login",
            data={"username": "testuser", "password": "Test123!"},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        self.token = response.json().get("access_token") if response.status_code == 200 else None
    
    @task
    def rapid_requests(self):
        """Make rapid sequential requests."""
        if not self.token:
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Simulate user clicking around quickly
        self.client.get("/health")
        self.client.get("/api/v1/users/me", headers=headers)
        self.client.get("/api/v1/users/count", headers=headers)


class EnduranceTestUser(HttpUser):
    """
    Endurance test scenario - long-duration stability test.
    
    Tests for memory leaks, connection leaks, or
    performance degradation over time.
    """
    
    wait_time = between(2, 5)  # Realistic sustained load
    
    def on_start(self):
        """Setup for long-running test."""
        self.request_count = 0
        response = self.client.post(
            "/api/v1/auth/login",
            data={"username": "testuser", "password": "Test123!"},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        self.token = response.json().get("access_token") if response.status_code == 200 else None
    
    @task
    def sustained_load(self):
        """
        Steady, consistent requests over time.
        Tracks request count to detect degradation.
        """
        if not self.token:
            return
        
        self.request_count += 1
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Vary the request pattern
        if self.request_count % 10 == 0:
            # Every 10th request, do something heavier
            self.client.get("/api/v1/users/?skip=0&limit=100", headers=headers)
        else:
            # Light requests most of the time
            self.client.get("/api/v1/users/me", headers=headers)


# Custom event handlers for better insights
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    logger.info("=" * 60)
    logger.info(f"Performance Test Starting: {datetime.now()}")
    logger.info(f"Target: {environment.host}")
    logger.info("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops - log summary."""
    logger.info("=" * 60)
    logger.info("Performance Test Complete")
    logger.info(f"Total Requests: {environment.stats.total.num_requests}")
    logger.info(f"Total Failures: {environment.stats.total.num_failures}")
    logger.info(f"Average Response Time: {environment.stats.total.avg_response_time:.2f}ms")
    logger.info(f"Requests/sec: {environment.stats.total.total_rps:.2f}")
    logger.info("=" * 60)


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    """
    Track slow requests for analysis.
    In production, you'd send this to monitoring.
    """
    if response_time > 1000:  # Slower than 1 second
        logger.warning(
            f"Slow request detected: {name} took {response_time:.2f}ms"
        )
