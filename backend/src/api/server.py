import uuid
import logging
from fastapi import FastAPI

from pydantic import BaseModel
from typing import List, Optional

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from backend.src.api.telemetry import setup_telemetry
setup_telemetry()

# Import workflow graph
from backend.src.graph.workflow import app as compliance_graph

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api-server")

# Initialize FastAPI app
app = FastAPI(
    title="Brand Guardian Compliance QA API",
    description="API for brand compliance quality assurance",
    version="1.0.0"
)

# Base models
class AuditRequest(BaseModel):
    video_url: str

class ComplainceIssue(BaseModel):
    category: str
    severity: str
    description: str

class AuditResponse(BaseModel):
    session_id: str
    video_id: str
    status: str
    final_report: str
    compliance_results: List[ComplainceIssue]

# Define the main endpoint
@app.post("/audit", response_model=AuditResponse)
async def audit_video(request: AuditRequest):
    """
    Audit a video for brand compliance violations.
    
    Args:
        request: AuditRequest containing the video URL
        
    Returns:
        AuditResponse with audit results
    """
    # Generate session ID
    session_id = str(uuid.uuid4())
    video_id_short = f"vid_{session_id[:8]}"
    logger.info(f"Received audit request for video: {request.video_url} for Session: {session_id}")\
    
    # Graph Inputs
    initial_inputs = {
        "video_url": request.video_url,
        "video_id": video_id_short,
        "compliance_results": [],
        "errors": []
    }

    try:
        # Run the graph
        final_state = compliance_graph.invoke(initial_inputs)
        logger.info(f"Graph execution completed for video: {request.video_url}")
        
        # Return the result
        return AuditResponse(
            session_id=session_id,
            video_id=final_state.get("video_id", video_id_short),
            status=final_state.get("final_status", "UNKNOWN"),
            final_report=final_state.get("final_report", "No Report Generated"),
            compliance_results=final_state.get("compliance_results", [])
        )
    except Exception as e:
        logger.error(f"Error processing video: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing video: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health_check():
    """
    Health check endpoint to verify the API is running.
    
    Returns:
        Dictionary with status and message
    """
    return {
        "status": "healthy",
        "message": "Brand Guardian Compliance QA API is running",
        "version": "1.0.0"
    }

