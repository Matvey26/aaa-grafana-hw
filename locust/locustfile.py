import random

from locust import HttpUser, between, task


MODELS = ["logreg", "random_forest", "gradient_boosting"]
GENDERS = ["female", "male", "unknown"]


class MLUser(HttpUser):
    wait_time = between(0.2, 1.2)

    @task(12)
    def predict(self):
        model_type = random.choice(MODELS)
        gender = random.choice(GENDERS)
        payload = {
            "ModelType": model_type,
            "Gender": gender,
            "age": random.randint(18, 75),
            "income": random.randint(15000, 180000),
            "score": random.random(),
        }
        headers = {
            "x-model-type": model_type,
            "x-gender": gender,
        }
        self.client.post("/predict", json=payload, headers=headers, name="/predict")

    @task(1)
    def health(self):
        self.client.get("/health", name="/health")
