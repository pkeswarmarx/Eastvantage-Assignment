from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main
from app.database import Base, get_db


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    monkeypatch.setattr(main, "engine", test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_create_get_update_delete_address(client: TestClient) -> None:
    payload = {
        "line1": "Ayala Avenue",
        "city": "Makati",
        "country": "Philippines",
        "latitude": 14.5547,
        "longitude": 121.0244,
    }

    created = client.post("/addresses", json=payload)
    assert created.status_code == 201
    address_id = created.json()["id"]

    listed = client.get("/addresses")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(f"/addresses/{address_id}", json={"city": "Taguig"})
    assert updated.status_code == 200
    assert updated.json()["city"] == "Taguig"

    deleted = client.delete(f"/addresses/{address_id}")
    assert deleted.status_code == 204

    missing = client.get(f"/addresses/{address_id}")
    assert missing.status_code == 404


def test_nearby_returns_only_addresses_within_distance(client: TestClient) -> None:
    client.post(
        "/addresses",
        json={
            "line1": "Times Square",
            "city": "New York",
            "latitude": 40.758,
            "longitude": -73.9855,
        },
    )
    client.post(
        "/addresses",
        json={
            "line1": "Santa Monica Pier",
            "city": "Santa Monica",
            "latitude": 34.0101,
            "longitude": -118.4965,
        },
    )

    response = client.get(
        "/addresses/nearby",
        params={"latitude": 40.73061, "longitude": -73.935242, "distance_km": 10},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["line1"] == "Times Square"
    assert data[0]["distance_km"] <= 10


def test_validation_rejects_bad_coordinates(client: TestClient) -> None:
    response = client.post(
        "/addresses",
        json={"line1": "Invalid", "latitude": 120, "longitude": 10},
    )
    assert response.status_code == 422

    created = client.post(
        "/addresses",
        json={"line1": "Valid", "latitude": 10, "longitude": 20},
    )
    assert created.status_code == 201

    null_update = client.patch(
        f"/addresses/{created.json()['id']}",
        json={"latitude": None},
    )
    assert null_update.status_code == 422

    nearby = client.get(
        "/addresses/nearby",
        params={"latitude": 10, "longitude": 20, "distance_km": 0},
    )
    assert nearby.status_code == 422
