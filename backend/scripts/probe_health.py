"""Call the real /health handler against the real Supabase client."""

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        print("status code:", response.status_code)
        print("body:", response.json())


if __name__ == "__main__":
    main()
