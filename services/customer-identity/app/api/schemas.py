"""Schémas Pydantic — DTO entrée/sortie API (pas de logique métier)."""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=5, max_length=500)
    id_document_ref: str = Field(min_length=3, max_length=100)


class VerifyIdentityRequest(BaseModel):
    otp_code: str = Field(min_length=6, max_length=6)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class MfaVerifyRequest(BaseModel):
    mfa_token: str
    otp_code: str = Field(min_length=6, max_length=6)
