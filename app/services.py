import logging

from geopy.distance import geodesic
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .models import Address
from .schemas import AddressCreate, AddressRead, AddressUpdate, NearbyAddress


logger = logging.getLogger(__name__)


class AddressNotFoundError(Exception):
    pass


class DatabaseOperationError(Exception):
    pass


def create_address(db: Session, payload: AddressCreate) -> Address:
    address = Address(**payload.model_dump())
    try:
        db.add(address)
        db.commit()
        db.refresh(address)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create address")
        raise DatabaseOperationError("Could not create address") from exc

    logger.info("Address created", extra={"address_id": address.id})
    return address


def list_addresses(db: Session) -> list[Address]:
    logger.info("Listing addresses")
    try:
        return list(db.scalars(select(Address).order_by(Address.id)))
    except SQLAlchemyError as exc:
        logger.exception("Failed to list addresses")
        raise DatabaseOperationError("Could not list addresses") from exc


def get_address(db: Session, address_id: int) -> Address:
    try:
        address = db.get(Address, address_id)
    except SQLAlchemyError as exc:
        logger.exception("Failed to get address", extra={"address_id": address_id})
        raise DatabaseOperationError("Could not get address") from exc

    if address is None:
        logger.warning("Address not found", extra={"address_id": address_id})
        raise AddressNotFoundError

    return address


def update_address(db: Session, address_id: int, payload: AddressUpdate) -> Address:
    address = get_address(db, address_id)
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(address, field, value)

    try:
        db.commit()
        db.refresh(address)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to update address", extra={"address_id": address_id})
        raise DatabaseOperationError("Could not update address") from exc

    logger.info("Address updated", extra={"address_id": address.id})
    return address


def delete_address(db: Session, address_id: int) -> None:
    address = get_address(db, address_id)

    try:
        db.delete(address)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to delete address", extra={"address_id": address_id})
        raise DatabaseOperationError("Could not delete address") from exc

    logger.info("Address deleted", extra={"address_id": address_id})


def find_nearby_addresses(
    db: Session,
    latitude: float,
    longitude: float,
    distance_km: float,
) -> list[NearbyAddress]:
    origin = (latitude, longitude)
    matches: list[NearbyAddress] = []

    for address in list_addresses(db):
        address_location = (address.latitude, address.longitude)
        measured_distance = geodesic(origin, address_location).km

        if measured_distance <= distance_km:
            address_data = AddressRead.model_validate(address).model_dump()
            matches.append(
                NearbyAddress(
                    **address_data,
                    distance_km=round(measured_distance, 3),
                )
            )

    logger.info(
        "Nearby address search completed",
        extra={"matches": len(matches), "distance_km": distance_km},
    )
    return sorted(matches, key=lambda item: item.distance_km)
