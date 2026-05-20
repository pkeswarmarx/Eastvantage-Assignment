from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AddressBase(BaseModel):
    line1: str = Field(..., min_length=1, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=30)
    country: str | None = Field(default=None, max_length=100)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

    @field_validator("line1")
    @classmethod
    def line1_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("line1 cannot be blank")
        return stripped


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    line1: str | None = Field(default=None, min_length=1, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=30)
    country: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("line1")
    @classmethod
    def line1_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("line1 cannot be null")

        stripped = value.strip()
        if not stripped:
            raise ValueError("line1 cannot be blank")
        return stripped

    @field_validator("latitude", "longitude")
    @classmethod
    def coordinates_must_not_be_null(cls, value: float | None) -> float | None:
        if value is None:
            raise ValueError("coordinates cannot be null")
        return value


class AddressRead(AddressBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime | None = None


class NearbyAddress(AddressRead):
    distance_km: float
