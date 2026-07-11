from pydantic import EmailStr

from app.schemas.brand import BrandCreate
from app.schemas.common import BaseSchema


class LoginRequest(BaseSchema):
    email: EmailStr
    password: str


class RegisterRequest(BaseSchema):
    email: EmailStr
    password: str
    brand: BrandCreate


class TokenOut(BaseSchema):
    access_token: str
    token_type: str = "bearer"
