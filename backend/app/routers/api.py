from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from ..database import get_db
from ..models import User, Task, TaskUpdate, Interview
from ..schemas import LoginIn, RegisterIn, TaskIn, TaskStatusIn, UpdateIn, InterviewIn, UserOut
from ..auth import current_user, require_role, verify_password, hash_password, create_token
from ..websocket import manager

router = APIRouter(prefix="/api")

def task_json(task):
    return {"id":task.id,"title":task.title,"description":task.description,"priority":task.priority,"status":task.status,"progress":task.progress,"deadline":task.deadline,"assignee_id":task.assignee_id,"assignee_name":task.assignee.name if task.assignee else "Unassigned","created_at":task.created_at,"updated_at":task.updated_at,"updates":[{"id":u.id,"comment":u.comment,"status":u.status,"progress":u.progress,"created_at":u.created_at,"user_name":u.user.name if u.user else ""} for u in task.updates]}

@router.post("/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token":create_token(user),"token_type":"bearer","user":UserOut.model_validate(user)}

@router.post("/auth/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if data.role != "hr":
        raise HTTPException(400, "Self-registration creates Virtual HR accounts only")
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(409, "Email already registered")
    user=User(name=data.name,email=data.email.lower(),hashed_password=hash_password(data.password),role=data.role)
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token":create_token(user),"token_type":"bearer","user":UserOut.model_validate(user)}

@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)): return user

@router.get("/users")
def users(db: Session=Depends(get_db), user: User=Depends(current_user)):
    return [UserOut.model_validate(u) for u in db.query(User).filter(User.active == True).all()]

@router.post("/tasks", status_code=201)
async def create_task(data: TaskIn, db: Session=Depends(get_db), user: User=Depends(require_role("employer"))):
    if data.priority not in ("Low","Medium","High"): raise HTTPException(400,"Invalid priority")
    assignee_id=data.assignee_id or db.query(User.id).filter(User.role=="hr").scalar()
    if not assignee_id or not db.query(User).filter(User.id==assignee_id,User.role=="hr").first(): raise HTTPException(400,"Choose a Virtual HR assignee")
    task=Task(**data.model_dump(exclude={"assignee_id"}), assignee_id=assignee_id, created_by_id=user.id)
    db.add(task); db.commit(); db.refresh(task); task=db.query(Task).options(joinedload(Task.assignee)).get(task.id)
    result=task_json(task); await manager.broadcast({"type":"task.created","task":result}); return result

@router.get("/tasks")
def list_tasks(db: Session=Depends(get_db), user: User=Depends(current_user)):
    query=db.query(Task).options(joinedload(Task.assignee),joinedload(Task.updates).joinedload(TaskUpdate.user))
    if user.role=="hr": query=query.filter(Task.assignee_id==user.id)
    return [task_json(t) for t in query.order_by(Task.updated_at.desc()).all()]

@router.get("/tasks/{task_id}")
def get_task(task_id:int, db:Session=Depends(get_db), user:User=Depends(current_user)):
    task=db.query(Task).options(joinedload(Task.assignee),joinedload(Task.updates).joinedload(TaskUpdate.user)).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    if user.role=="hr" and task.assignee_id!=user.id: raise HTTPException(403,"Task is assigned to another user")
    return task_json(task)

@router.put("/tasks/{task_id}")
async def edit_task(task_id:int,data:TaskIn,db:Session=Depends(get_db),user:User=Depends(require_role("employer"))):
    if data.priority not in ("Low","Medium","High"): raise HTTPException(400,"Invalid priority")
    if data.status not in ("Pending","In progress","Completed"): raise HTTPException(400,"Invalid status")
    task=db.query(Task).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    for key,value in data.model_dump(exclude={"assignee_id"}).items(): setattr(task,key,value)
    if data.assignee_id:
        if not db.query(User).filter(User.id==data.assignee_id,User.role=="hr").first(): raise HTTPException(400,"Choose a Virtual HR assignee")
        task.assignee_id=data.assignee_id
    task.updated_at=datetime.utcnow(); db.commit(); db.refresh(task)
    result=task_json(db.query(Task).options(joinedload(Task.assignee)).get(task.id)); await manager.broadcast({"type":"task.updated","task":result}); return result

@router.delete("/tasks/{task_id}")
async def delete_task(task_id:int,db:Session=Depends(get_db),user:User=Depends(require_role("employer"))):
    task=db.query(Task).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    db.delete(task); db.commit(); await manager.broadcast({"type":"task.deleted","task_id":task_id}); return {"ok":True}

@router.patch("/tasks/{task_id}/status")
async def change_status(task_id:int,data:TaskStatusIn,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if data.status not in ("Pending","In progress","Completed"): raise HTTPException(400,"Invalid status")
    task=db.query(Task).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    if user.role=="hr" and task.assignee_id!=user.id: raise HTTPException(403,"Task is assigned to another user")
    task.status=data.status; task.progress=100 if data.status=="Completed" else data.progress; task.updated_at=datetime.utcnow()
    db.add(TaskUpdate(task_id=task.id,user_id=user.id,status=task.status,progress=task.progress,comment="Status updated")); db.commit(); db.refresh(task)
    result=task_json(db.query(Task).options(joinedload(Task.assignee)).get(task.id)); await manager.broadcast({"type":"task.updated","task":result}); return result

@router.post("/tasks/{task_id}/updates",status_code=201)
async def add_update(task_id:int,data:UpdateIn,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if data.status and data.status not in ("Pending","In progress","Completed"): raise HTTPException(400,"Invalid status")
    task=db.query(Task).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    if user.role=="hr" and task.assignee_id!=user.id: raise HTTPException(403,"Task is assigned to another user")
    if data.status: task.status=data.status
    if data.progress is not None: task.progress=data.progress
    if task.status=="Completed": task.progress=100
    task.updated_at=datetime.utcnow(); db.add(TaskUpdate(task_id=task.id,user_id=user.id,status=task.status,progress=task.progress,comment=data.comment)); db.commit()
    result=task_json(db.query(Task).options(joinedload(Task.assignee),joinedload(Task.updates).joinedload(TaskUpdate.user)).get(task.id)); await manager.broadcast({"type":"task.updated","task":result}); return result

@router.post("/interviews",status_code=201)
def create_interview(data:InterviewIn,db:Session=Depends(get_db),user:User=Depends(require_role("employer"))):
    if data.mode not in ("Voice","Video","Chat"): raise HTTPException(400,"Mode must be Voice, Video or Chat")
    item=Interview(**data.model_dump(),created_by_id=user.id); db.add(item); db.commit(); db.refresh(item); return item

@router.get("/interviews")
def interviews(db:Session=Depends(get_db),user:User=Depends(current_user)):
    return db.query(Interview).order_by(Interview.scheduled_at.asc()).all()

@router.get("/interviews/{interview_id}")
def get_interview(interview_id:int,db:Session=Depends(get_db),user:User=Depends(current_user)):
    item=db.query(Interview).filter(Interview.id==interview_id).first()
    if not item: raise HTTPException(404,"Interview not found")
    return item

@router.put("/interviews/{interview_id}")
def update_interview(interview_id:int,data:InterviewIn,db:Session=Depends(get_db),user:User=Depends(require_role("employer"))):
    if data.mode not in ("Voice","Video","Chat"): raise HTTPException(400,"Mode must be Voice, Video or Chat")
    if data.status not in ("Scheduled","Completed","Cancelled"): raise HTTPException(400,"Invalid interview status")
    item=db.query(Interview).filter(Interview.id==interview_id).first()
    if not item: raise HTTPException(404,"Interview not found")
    for key,value in data.model_dump().items(): setattr(item,key,value)
    db.commit(); db.refresh(item); return item

@router.get("/dashboard/stats")
def stats(db:Session=Depends(get_db),user:User=Depends(current_user)):
    q=db.query(Task)
    if user.role=="hr": q=q.filter(Task.assignee_id==user.id)
    tasks=q.all(); return {"total_tasks":len(tasks),"pending":sum(t.status=="Pending" for t in tasks),"in_progress":sum(t.status=="In progress" for t in tasks),"completed":sum(t.status=="Completed" for t in tasks),"scheduled_interviews":db.query(Interview).filter(Interview.scheduled_at>=datetime.utcnow(),Interview.status=="Scheduled").count()}

@router.get("/dashboard/activities")
def activities(db:Session=Depends(get_db),user:User=Depends(current_user)):
    q=db.query(TaskUpdate).join(Task).order_by(TaskUpdate.created_at.desc())
    if user.role=="hr": q=q.filter(Task.assignee_id==user.id)
    return [{"id":u.id,"task_title":u.task.title,"user_name":u.user.name,"comment":u.comment,"status":u.status,"progress":u.progress,"created_at":u.created_at} for u in q.limit(12).all()]
