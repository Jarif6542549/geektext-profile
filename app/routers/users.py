from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CreditCard, User
from app.schemas import CreditCardCreate, CreditCardOut, UserCreate, UserOut, UserUpdate
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["Profile Management"])


def _get_user_or_404(db: Session, username: str) -> User:
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.post("", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Create a user with username and password, plus optional name, email and home address."""
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        name=payload.name,
        email=payload.email,
        home_address=payload.home_address,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/{username}", response_model=UserOut)
def get_user(username: str, db: Session = Depends(get_db)):
    """Retrieve a user and their fields by username. The password is never returned."""
    return _get_user_or_404(db, username)


@router.patch("/{username}", response_model=UserOut)
def update_user(username: str, payload: UserUpdate, db: Session = Depends(get_db)):
    """Update any user field except email."""
    user = _get_user_or_404(db, username)
    changes = payload.model_dump(exclude_unset=True)

    if "email" in changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email cannot be updated"
        )
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided to update"
        )

    if "password" in changes:
        user.password_hash = hash_password(changes.pop("password"))
    for field, value in changes.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/{username}/credit-cards",
    status_code=status.HTTP_201_CREATED,
    response_model=CreditCardOut,
)
def create_credit_card(username: str, payload: CreditCardCreate, db: Session = Depends(get_db)):
    """Create a credit card that belongs to a user. Only the last four digits are stored."""
    user = _get_user_or_404(db, username)
    card = CreditCard(
        user_id=user.id,
        card_holder=payload.card_holder,
        last_four=payload.card_number[-4:],
        expiration_month=payload.expiration_month,
        expiration_year=payload.expiration_year,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card
