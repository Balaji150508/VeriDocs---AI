from typing import Optional
from pydantic import BaseModel


class PANFormSchema(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    father_name: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None
    present_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    source_of_income: Optional[str] = None
