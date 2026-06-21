import operator
from typing import Annotated, Dict, List, Any, Optional, TypedDict

# Define the schema for a single compliance result
class ComplainceIssue(TypedDict):
    category: str # Category of violation
    description: str # Specific Detail of violation
    severity: str # Severity level
    timestamp: Optional[str] # Timestamp of violation

# Define the Global Graph State
class VideoAuditState(TypedDict):
    '''
    Defines the data schema for Langgraph execution content

    This is the main container that holds all the information about the audit from initial URL to final report
    '''

    # Input Parameters
    video_id: str
    video_url: str
    
    # Ingestion and Extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any] # { "duration": 120, "resolution": "1920x1080", "format": "mp4" }
    transcript: Optional[str] # Fully extracted speech to text
    ocr_text: List[str]

    # Analysis Output - Stores the list of all violations found by AI
    compliance_results: Annotated[List[ComplainceIssue], operator.add]

    # Final Deliverables
    final_status: str # PASS | FAIL
    final_report: str # Markdown report

    # Error Handling
    errors: Annotated[List[str], operator.add]
