import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from .database import get_db
from .schemas import AddressCreate, AddressRead, AddressUpdate, NearbyAddress
from .services import (
    AddressNotFoundError,
    DatabaseOperationError,
    create_address,
    delete_address,
    find_nearby_addresses,
    get_address,
    list_addresses,
    update_address,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/addresses", tags=["addresses"])
DbSession = Annotated[Session, Depends(get_db)]


def _database_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Database operation failed",
    )


@router.post("", response_model=AddressRead, status_code=status.HTTP_201_CREATED)
def create(payload: AddressCreate, db: DbSession) -> AddressRead:
    logger.info("Create address request received")
    try:
        return create_address(db, payload)
    except DatabaseOperationError as exc:
        raise _database_error() from exc


@router.get("", response_model=list[AddressRead])
def list_all(db: DbSession) -> list[AddressRead]:
    logger.info("List addresses request received")
    try:
        return list_addresses(db)
    except DatabaseOperationError as exc:
        raise _database_error() from exc


@router.get("/nearby", response_model=list[NearbyAddress])
def nearby(
    db: DbSession,
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
    distance_km: Annotated[float, Query(gt=0)],
) -> list[NearbyAddress]:
    logger.info("Nearby address request received")
    try:
        return find_nearby_addresses(db, latitude, longitude, distance_km)
    except DatabaseOperationError as exc:
        raise _database_error() from exc


@router.get("/{address_id}", response_model=AddressRead)
def get_one(address_id: int, db: DbSession) -> AddressRead:
    logger.info("Get address request received", extra={"address_id": address_id})
    try:
        return get_address(db, address_id)
    except AddressNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found") from exc
    except DatabaseOperationError as exc:
        raise _database_error() from exc


@router.patch("/{address_id}", response_model=AddressRead)
def update(address_id: int, payload: AddressUpdate, db: DbSession) -> AddressRead:
    logger.info("Update address request received", extra={"address_id": address_id})
    if not payload.model_dump(exclude_unset=True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field is required",
        )

    try:
        return update_address(db, address_id, payload)
    except AddressNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found") from exc
    except DatabaseOperationError as exc:
        raise _database_error() from exc


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(address_id: int, db: DbSession) -> Response:
    logger.info("Delete address request received", extra={"address_id": address_id})
    try:
        delete_address(db, address_id)
    except AddressNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found") from exc
    except DatabaseOperationError as exc:
        raise _database_error() from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
