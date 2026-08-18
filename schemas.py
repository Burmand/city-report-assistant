# Define and validate structured data used by the application and API
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

# Define and validate the complaint data recieved from the client
class ComplaintCreate(BaseModel):
    account_id:str = Field(min_length=1, max_length=100)
    message:str = Field(min_length=10, max_length=5000)
    region:str = Field(min_length=1, max_length=100)
    affected_service:str = Field(min_length=1, max_length=100)
    reported_at:datetime

# Define the complaint data returned to the client
class ComplaintResponse(ComplaintCreate):
    model_config = ConfigDict(from_attributes=True)
    id:int

