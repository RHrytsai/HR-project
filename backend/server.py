import os
import uuid
import shutil
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(MONGO_URL)
db = client.actor_catalog

# Create uploads directory
os.makedirs("uploads", exist_ok=True)

# Mount static files
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Pydantic models
class Actor(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    photo_url: Optional[str] = None
    description: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class ActorCreate(BaseModel):
    name: str
    description: str

class ActorUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

# Helper functions
def prepare_for_mongo(data):
    """Convert data for MongoDB storage"""
    if isinstance(data, dict):
        return {k: v for k, v in data.items() if k != '_id'}
    return data

def parse_from_mongo(item):
    """Parse data from MongoDB"""
    if item and '_id' in item:
        del item['_id']
    return item

# API Routes
@app.get("/")
async def root():
    return {"message": "Actor Catalog API"}

@app.get("/api/actors", response_model=List[Actor])
async def get_actors():
    """Get all actors"""
    try:
        actors = await db.actors.find().to_list(length=None)
        return [Actor(**parse_from_mongo(actor)) for actor in actors]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching actors: {str(e)}")

@app.get("/api/actors/{actor_id}", response_model=Actor)
async def get_actor(actor_id: str):
    """Get single actor by ID"""
    try:
        actor = await db.actors.find_one({"id": actor_id})
        if not actor:
            raise HTTPException(status_code=404, detail="Actor not found")
        return Actor(**parse_from_mongo(actor))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching actor: {str(e)}")

@app.post("/api/actors", response_model=Actor)
async def create_actor(
    name: str = Form(...),
    description: str = Form(...),
    photo: Optional[UploadFile] = File(None)
):
    """Create new actor"""
    try:
        actor_id = str(uuid.uuid4())
        photo_url = None
        
        # Handle photo upload
        if photo:
            # Validate file type
            if not photo.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="File must be an image")
            
            # Generate unique filename
            file_extension = os.path.splitext(photo.filename)[1]
            filename = f"{actor_id}{file_extension}"
            file_path = f"uploads/{filename}"
            
            # Save file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)
            
            photo_url = f"/uploads/{filename}"
        
        # Create actor data
        actor_data = {
            "id": actor_id,
            "name": name,
            "description": description,
            "photo_url": photo_url,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Save to database
        await db.actors.insert_one(prepare_for_mongo(actor_data))
        
        return Actor(**actor_data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating actor: {str(e)}")

@app.put("/api/actors/{actor_id}", response_model=Actor)
async def update_actor(
    actor_id: str,
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None)
):
    """Update actor"""
    try:
        # Check if actor exists
        existing_actor = await db.actors.find_one({"id": actor_id})
        if not existing_actor:
            raise HTTPException(status_code=404, detail="Actor not found")
        
        # Prepare update data
        update_data = {}
        if name is not None:
            update_data["name"] = name
        if description is not None:
            update_data["description"] = description
        
        # Handle photo upload
        if photo:
            # Validate file type
            if not photo.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="File must be an image")
            
            # Delete old photo if exists
            old_photo_url = existing_actor.get('photo_url')
            if old_photo_url and old_photo_url.startswith('/uploads/'):
                old_file_path = old_photo_url[1:]  # Remove leading /
                if os.path.exists(old_file_path):
                    os.remove(old_file_path)
            
            # Generate unique filename
            file_extension = os.path.splitext(photo.filename)[1]
            filename = f"{actor_id}{file_extension}"
            file_path = f"uploads/{filename}"
            
            # Save file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)
            
            update_data["photo_url"] = f"/uploads/{filename}"
        
        # Update in database
        if update_data:
            await db.actors.update_one(
                {"id": actor_id},
                {"$set": update_data}
            )
        
        # Return updated actor
        updated_actor = await db.actors.find_one({"id": actor_id})
        return Actor(**parse_from_mongo(updated_actor))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating actor: {str(e)}")

@app.delete("/api/actors/{actor_id}")
async def delete_actor(actor_id: str):
    """Delete actor"""
    try:
        # Get actor to delete photo
        actor = await db.actors.find_one({"id": actor_id})
        if not actor:
            raise HTTPException(status_code=404, detail="Actor not found")
        
        # Delete photo file if exists
        photo_url = actor.get('photo_url')
        if photo_url and photo_url.startswith('/uploads/'):
            file_path = photo_url[1:]  # Remove leading /
            if os.path.exists(file_path):
                os.remove(file_path)
        
        # Delete from database
        result = await db.actors.delete_one({"id": actor_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Actor not found")
        
        return JSONResponse(content={"message": "Actor deleted successfully"})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting actor: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)