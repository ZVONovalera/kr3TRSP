from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta

app = FastAPI()
security = HTTPBearer()
SECRET_KEY = "secret"
ALGORITHM = "HS256"
users_db = {
    "admin": {"password": "admin123", "role": "admin"},
    "user": {"password": "user123", "role": "user"},
    "guest": {"password": "guest123", "role": "guest"}
}

def create_token(username: str, role: str) -> str:
    payload = {
        "sub": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=30)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

def require_role(required_role: str):
    def role_checker(payload=Depends(verify_token)):
        if payload.get("role") != required_role:
            raise HTTPException(status_code=403, detail="Wrong permissions")
        return payload

    return role_checker

@app.post("/login")
def login(username: str, password: str):
    user = users_db.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Wrong credentials")

    token = create_token(username, user["role"])
    return {"access_token": token, "token_type": "bearer"}

@app.post("/register")
def register(username: str, password: str, role: str = "guest"):
    if username in users_db:
        raise HTTPException(status_code=400, detail="User exists")
    users_db[username] = {"password": password, "role": role}
    return {"message": f"User {username} created with role {role}"}

@app.get("/public")
def public():
    return {"message": "Every role can see this"}

@app.get("/admin_only")
def admin_only(payload=Depends(require_role("admin"))):
    return {"message": f"admin {payload['sub']}"}

@app.get("/user_or_admin")
def user_or_admin(payload=Depends(verify_token)):
    role = payload.get("role")
    if role not in ["admin", "user"]:
        raise HTTPException(status_code=403, detail="Only users and admins allowed")
    return {"message": f" {payload['sub']}','{role} access."}

@app.get("/guest_only")
def guest_only(payload=Depends(require_role("guest"))):
    return {"message": f"{payload['sub']}, read-only access."}

@app.get("/protected_resource")
def protected(payload=Depends(verify_token)):
    role = payload.get("role")
    if role not in ["admin", "user"]:
        raise HTTPException(status_code=403, detail="Access denied. Admin or user only.")
    return {"message": f"Protected resource  {payload['sub']}, role {role}"}