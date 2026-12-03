import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv()
APP_ENV = os.getenv("APP_ENV", "development").lower()
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine, SessionLocal
from .models import User, Task, Interview
from .auth import hash_password
from .routers.api import router
from .websocket import manager

Base.metadata.create_all(bind=engine)
app=FastAPI(title="Salarite Virtual HR + ATS",version="1.0.0",description="Virtual HR task tracking and interview scheduling API")
frontend_origins = os.getenv("FRONTEND_ORIGINS", os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"))
allowed_origins = [origin.strip().rstrip("/") for origin in frontend_origins.split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

def seed():
    db=SessionLocal()
    try:
        if APP_ENV == "production":
            email = os.getenv("BOOTSTRAP_EMPLOYER_EMAIL", "").strip().lower()
            password = os.getenv("BOOTSTRAP_EMPLOYER_PASSWORD", "")
            if not email and not password:
                return
            if not email or len(password) < 12:
                raise RuntimeError("Set both BOOTSTRAP_EMPLOYER_EMAIL and a 12+ character BOOTSTRAP_EMPLOYER_PASSWORD")
            employer = db.query(User).filter_by(email=email).first()
            if not employer:
                db.add(User(name="Workspace Employer", email=email, hashed_password=hash_password(password), role="employer"))
                db.commit()
            return
        employer=db.query(User).filter_by(email="employer@salarite.com").first()
        if not employer:
            employer=User(name="Alex Morgan",email="employer@salarite.com",hashed_password=hash_password("Employer@123"),role="employer")
            hr=User(name="Samantha Lee",email="hr@salarite.com",hashed_password=hash_password("HR@123456"),role="hr")
            db.add_all([employer,hr]); db.commit(); db.refresh(employer); db.refresh(hr)
            db.add_all([Task(title="Review senior designer applicants",description="Screen the portfolio submissions and shortlist candidates for the design team.",priority="High",status="In progress",progress=65,assignee_id=hr.id,created_by_id=employer.id),Task(title="Schedule engineering interviews",description="Coordinate first round interviews for the backend engineer role.",priority="Medium",status="Pending",progress=0,assignee_id=hr.id,created_by_id=employer.id),Task(title="Prepare onboarding checklist",description="Create an onboarding plan for the incoming product analyst.",priority="Low",status="Completed",progress=100,assignee_id=hr.id,created_by_id=employer.id)])
            db.commit()
        if db.query(Interview).count()==0 and employer:
            db.add(Interview(candidate_name="Jordan Rivera",candidate_email="jordan.rivera@example.com",position="Product Designer",scheduled_at=(datetime.utcnow()+timedelta(days=1)).replace(hour=16,minute=0,second=0,microsecond=0),mode="Chat",notes="Portfolio review and product thinking.",created_by_id=employer.id)); db.commit()
    finally: db.close()
seed()

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/")
def health():
    return {"name": "Salarite Virtual HR + ATS", "status": "ok", "docs": "/docs"}

@app.websocket("/ws/tasks")
async def task_socket(websocket:WebSocket, token: str = ""):
    from jose import JWTError, jwt
    from .auth import SECRET_KEY, ALGORITHM
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        user_id=int(payload.get("sub",0))
        db=SessionLocal()
        try: user=db.query(User).filter(User.id==user_id,User.active==True).first()
        finally: db.close()
        if not user: raise ValueError("unknown user")
    except (JWTError,ValueError,TypeError):
        await websocket.close(code=1008)
        return
    await manager.connect(websocket, user.id, user.role)
    try:
        while True: await websocket.receive_text()
    except WebSocketDisconnect: manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
