from fastapi import FastAPI, Depends, status
from typing import Annotated
from sqlalchemy.orm import Session
from database import get_session
from models import Complaint
from schemas import ComplaintCreate, ComplaintResponse

app = FastAPI()

# Tell FastAPI to provide a database session when an endpoint needs one
SessionDependency = Annotated[Session, Depends(get_session)]

# Check whether the API is running
@app.get("/health")
def health() -> dict[str, str]:
    return{"status": "ok"}

# Accept, save, and return a new complaint
@app.post("/complaints", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint(
    complaint_data:ComplaintCreate,
    session:SessionDependency
) -> Complaint:
    # Convert the checked request data into a database object
    complaint = Complaint(**complaint_data.model_dump())

    # Save the complaint in PostgreSQL
    session.add(complaint)
    session.commit()

    # Reload the stored row
    session.refresh(complaint)

    # Return the saved complaint to the client
    return complaint