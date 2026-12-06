
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=3000)
