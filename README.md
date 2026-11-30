# Geek Text API: Profile Management

CEN 4010 Software Engineering I, Fall 2026. Profile Management feature by Jarif Hasan.

Built with Python, FastAPI, SQLAlchemy 2.0 and SQLite.

## Endpoints

| Method | Path | Description | Success |
|---|---|---|---|
| POST | /users | Create a user (username and password required; name, email, home address optional) | 201 |
| GET | /users/{username} | Retrieve a user and their fields | 200 |
| PATCH | /users/{username} | Update any field except email | 200 |
| POST | /users/{username}/credit-cards | Create a credit card for a user | 201 |

Errors: 404 when the user does not exist, 409 for a duplicate username, 400 when trying to change email or sending an empty update, 422 for invalid input (bad email, short password, invalid or expired card).

## Design notes

Passwords are hashed with PBKDF2-SHA256 and a random salt, and are never returned by the API. Card numbers are validated with the Luhn checksum, and only the last four digits are stored. The full number and the CVV are never saved.

## Run it

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to try every endpoint.

## Run the tests

```
pytest -v
```

## Project structure

```
app/
  main.py          FastAPI app and startup
  database.py      engine, session, Base
  models.py        User and CreditCard tables
  schemas.py       request and response validation
  security.py      password hashing
  routers/users.py the four Profile Management endpoints
tests/
  test_users.py    tests for all four user stories
```
