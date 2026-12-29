from typing import Optional
from pydantic import BaseModel, Field


class PassportPersonalInfo(BaseModel):
    given_name: Optional[str] = None
    surname: Optional[str] = None
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    place_of_birth: Optional[str] = None
    gender: Optional[str] = None
    marital_status: Optional[str] = None
    citizenship: Optional[str] = 'Indian'


class PassportFamilyInfo(BaseModel):
    father_name: Optional[str] = None
    mother_name: Optional[str] = None
    spouse_name: Optional[str] = None
    guardian_name: Optional[str] = None


class PassportContactInfo(BaseModel):
    mobile: Optional[str] = None
    email: Optional[str] = None
    alternate_phone: Optional[str] = None
    emergency_contact: Optional[str] = None


class PassportAddress(BaseModel):
    house_number: Optional[str] = None
    street: Optional[str] = None
    locality: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    country: Optional[str] = 'India'
    present_address: Optional[str] = None
    permanent_address: Optional[str] = None
    same_as_present: Optional[bool] = False


class PassportPreviousInfo(BaseModel):
    has_previous_passport: Optional[str] = 'No'
    previous_passport_number: Optional[str] = None
    issue_date: Optional[str] = None
    expiry_date: Optional[str] = None
    place_of_issue: Optional[str] = None


class PassportApplicationDetails(BaseModel):
    application_category: Optional[str] = 'Normal'
    passport_type: Optional[str] = 'Ordinary'
    booklet_preference: Optional[str] = '36 Pages'
    tatkaal: Optional[bool] = False


class PassportFormSchema(BaseModel):
    personal: PassportPersonalInfo = Field(default_factory=PassportPersonalInfo)
    family: PassportFamilyInfo = Field(default_factory=PassportFamilyInfo)
    contact: PassportContactInfo = Field(default_factory=PassportContactInfo)
    address: PassportAddress = Field(default_factory=PassportAddress)
    previous: PassportPreviousInfo = Field(default_factory=PassportPreviousInfo)
    application_details: PassportApplicationDetails = Field(default_factory=PassportApplicationDetails)
