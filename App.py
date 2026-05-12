from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from passlib.context import CryptContext
from secrets import compare_digest
import os
from fastapi.openapi.docs import get_swagger_ui_html
from dotenv import load_dotenv

load_dotenv()
MODE = os.getenv("MODE", "DEV")
DOCS_USER = os.getenv("DOCS_USER", "admin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "secret")

app =FastAPI(
    docs_url=None,
    redoc_url=None,
    openapi_url=None  )
security = HTTPBasic()
class UserBase(BaseModel):
    username: str
class User(UserBase):
    password: str

class UserinDB(UserBase):
    hashed_password: str


pwd_context = CryptContext(schemes = ["bcrypt"])


users_db = [
    UserinDB(**{"username": "user1", "hashed_password": "pass1"}),
    UserinDB(**{"username": "user2", "hashed_password": "pass2"})
]


def docs_auth(credentials: HTTPBasicCredentials = Depends(HTTPBasic())):

    username_ok = compare_digest(credentials.username, DOCS_USER)
    password_ok = compare_digest(credentials.password, DOCS_PASSWORD)

    if not (username_ok and password_ok):
        raise HTTPException(
            status_code=401,
            headers={"WWW-Authenticate": "Basic"}
        )
    return True


if MODE == "DEV":
    @app.get("/docs", include_in_schema=False)
    async def custom_docs(_=Depends(docs_auth)):
        return get_swagger_ui_html(openapi_url="/openapi.json", title="My API")


    @app.get("/openapi.json", include_in_schema=False)
    async def custom_openapi(_=Depends(docs_auth)):
        return app.openapi()


def auth_user(credentials: HTTPBasicCredentials = Depends(security)):
    user_in_db = None
    for user in users_db:
        if compare_digest(user.username, credentials.username):
            user_in_db = user
            break
    if not user_in_db:
        raise HTTPException(status_code=401,  headers={"WWW-Authenticate": "Basic"})

    if not pwd_context.verify(credentials.password, user_in_db.hashed_password):
        raise HTTPException(status_code=401,  headers={"WWW-Authenticate": "Basic"})
    return UserBase(username=user_in_db.username)


@app.post("/login")
def login(loggedUser : UserBase = Depends(auth_user)):

    #if is_valid:
      # return {"message": "You got my secret, welcome"}
    #else:
       # raise HTTPException(status_code=401)
    return {"message": "Successful!"}


@app.post("/register")
def register(userInput: User):
    hashed_passwrod = pwd_context.hash(userInput.password)
    new_user = UserinDB(
        username=userInput.username,
        hashed_password=hashed_passwrod
    )
    users_db.append(new_user)
    return {"message" : "Successful!"}
@app.get("/login")
def login(loggedUser: UserBase = Depends(auth_user)):
    return {"message": f"welcome, {loggedUser.username}!"}
