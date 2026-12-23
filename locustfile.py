import os

from dotenv import load_dotenv
from locust import HttpUser, task, between

load_dotenv(".env.locust")

class APIShieldUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        api_key = os.getenv("APISHIELD_API_KEY")

        if not api_key:
            raise RuntimeError(
                "APISHIELD_API_KEY environment variable is not set"
            )

        self.client.headers.update({
            "X-API-Key": api_key
        })

    @task
    def get_protected_profile(self):
        self.client.get(
            "/protected/profile",
            name="/protected/profile",
        )