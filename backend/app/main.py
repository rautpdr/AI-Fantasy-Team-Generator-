from fastapi import FastAPI
from app.database import engine , Base
from fastapi.middleware.cors import CORSMiddleware
from app.models import db_models
from app.routes import matches , players , team



#creating al db tables defined in db_models.py
Base.metadata.create_all(bind=engine)


#initialise fastapi app
app = FastAPI(title="IPL Fantasy AI" , description="API for IPL Fantasy Team Creation using AI" , version="1.0")


#CORS middleware to allow requests from frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#registers routers defined in matched.py to app
app.include_router(matches.router)
app.include_router(players.router)
app.include_router(team.router)


#health check endpoint
@app.get("/health")
def root():
    return {"status" : "IPL Fantasy AI API is running!"}
