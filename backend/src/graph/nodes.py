import json
import os
import logging
import re
import typing
from typing import Dict, Any, List

from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage

# Import State Schema
from backend.src.graph.state import ComplainceIssue, VideoAuditState

# Import Services
from backend.src.services.video_indexer import VideoIndexerService

# Configure the logger
logger = logging.getLogger("brand-guardian")
logging.basicConfig(level=logging.INFO)

# Node 1: Indexer - Responsible for converting video to text
def index_video_node(
    state: VideoAuditState
) -> Dict[str, Any]:
    '''
    Downloads the youtube video from the url
    Uploads to the Azure Video Indexer
    Extracts the Insights
    '''
    video_url = state.get("video_url")
    video_id_input = state.get("video_id", "vid_demo")

    logger.info(f"---------[Node: Video Indexer] Processing video: {video_url} with ID: {video_id_input} ---------")

    local_filename = "temp_audit_video.mp4"

    try:
        vi_service = VideoIndexerService()
        # Download video
        if "youtube.com" in video_url or "youtu.be" in video_url:
            local_path = vi_service.download_youtube_video(video_url, output_path=local_filename)
            logger.info(f"Downloaded video to: {local_path}")
        else:
            raise Exception("Please provide a valid YouTube URL")

        # Upload to Azure Video Indexer
        azure_video_id = vi_service.upload_video(local_path, video_name=video_id_input)
        logger.info(f"Uploaded video with ID: {azure_video_id}")

        # Clean Up
        if os.path.exists(local_path):
            os.remove(local_path)
            logger.info(f"Cleaned up temporary file: {local_path}")
        
        # Wait for processing to complete
        video_id = azure_video_id.get("id")
        raw_insights = vi_service.wait_for_processing(video_id)

        # Extract
        clean_data = vi_service.extract_data(raw_insights)
        logger.info(f"---------[Node: Video Indexer] Processing video complete ---------")

        return clean_data
        
    except Exception as e:
        logger.error(f"Error in Video Indexer Node: {str(e)}")
        return {
            "errors": [str(e)],
            "final_status": "FAIL",
            "transcript": "",
            "ocr_text": []
        }

# Node 2: Compliance Auditor
def audit_content_node(
    state: VideoAuditState
) -> Dict[str, Any]:
    '''
    Performs Retrieval Augmented Generation (RAG) to audit the content - Brand video
    '''
    logger.info("---------[Node: Compliance Auditor] Querying Knowledge Base & LLM ---------")
    
    transcript = state.get("transcript", "")
    if not transcript:
        logger.warning("No transcript available for compliance audit. Skipping compliance check.")
        return {
            "final_status": "FAIL",
            "final_report": "Audit Skipped because video processing failed (No Transcript)"
        }
    
    # Initialize clients
    llm = AzureChatOpenAI(
        azure_deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT"),
        openai_api_version = os.getenv("AZURE_OPENAI_API_VERSION"),
        temperature = 0.0
    )

    embeddings = AzureOpenAIEmbeddings(
        azure_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
        openai_api_version = os.getenv("AZURE_OPENAI_API_VERSION")
    )

    vector_store = AzureSearch(
        azure_search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT"),
        azure_search_key = os.getenv("AZURE_SEARCH_API_KEY"),
        index_name = os.getenv("AZURE_SEARCH_INDEX_NAME"),
        embedding_function = embeddings.embed_query
    )

    # RAG Retrieval
    ocr_text = state.get("ocr_text", [])
    query_text = f"{transcript} {''.join(ocr_text)}" # Combine transcript and OCR text
    docs = vector_store.similarity_search(query_text, k=3) # Top 3 results
    retrieved_rules = "\n\n".join([doc.page_content for doc in docs]) # Join the retrieved rules

    system_prompt = f"""
        You are a senior brand compliance auditor.
        OFFICIAL REGULATORY RULES:
        {retrieved_rules}
        INSTRUCTIONS:
        1. Analyse the Transcript and OCR Text given below.
        2. Identify ANY violations of the rules provided above.
        3. Return strictly JSON in the following format:
           {{
                "compliance_results": [
                    {{
                            "category": "Clain Validation",
                            "severity": "CRITICAL",
                            "description": "Explanation of the violation..."
                    }}
                ],
                "status": "FAIL",
                "final_report": "Summary of findings..."
            }}
        
        If no violations are found, set "status" to "PASS" and "compliance_results" to [].
    """
    
    user_message = f"""
        VIDEO_METADATA: {state.get("video_metadata", {})}
        TRANSCRIPT: {transcript}
        ON-SCREEN TEXT (OCR): {ocr_text}
    """
    
    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ])
        content = response.content
        
        # Clean data that are apart from JSON
        if "```" in content:
            match = re.search(r"```(?:json)?(.*?)```", content, re.DOTALL)
            if match:
                content = match.group(1).strip()
            else:
                # If regex fails but backticks exist, try simpler extraction
                content = content.replace("```json", "").replace("```", "").strip()

        audit_data = json.loads(content)

        logger.info("---------[Node: Compliance Auditor] Audit Complete ---------")
        
        return {
            "compliance_results": audit_data.get("compliance_results", []),
            "final_status": audit_data.get("status", "FAIL"),
            "final_report": audit_data.get("final_report", "No report generated")
        }
    except Exception as e:
        logger.error(f"Error in Audit node: {str(e)}")
        # Logging the raw response
        logger.error(f"Raw LLM response: {response.content if 'response' in locals() else 'None'}")
        return {
            "errors": [str(e)],
            "final_status": "FAIL"
        }