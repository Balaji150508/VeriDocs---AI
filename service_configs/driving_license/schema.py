from typing import Optional
from pydantic import BaseModel


class DrivingLicenceFormSchema(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    father_name: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None
    present_address: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    licence_category: Optional[str] = None
    existing_licence_number: Optional[str] = None
    licence_expiry: Optional[str] = None
    rto_code: Optional[str] = None
