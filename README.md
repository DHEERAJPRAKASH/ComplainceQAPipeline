# Brand Guardian Compliance QA Pipeline

An automated brand compliance quality assurance system that audits YouTube videos against regulatory guidelines using AI-powered analysis.

## Features

- **Video Processing**: Downloads and processes YouTube videos using Azure Video Indexer
- **Transcript Extraction**: Extracts speech-to-text transcripts and OCR text from videos
- **Compliance Audit**: Uses RAG (Retrieval Augmented Generation) to check content against regulatory rules
- **Knowledge Base**: Stores compliance rules in Azure AI Search for intelligent retrieval
- **Dual Interface**: Available as both CLI tool and REST API
- **Telemetry**: Integrated with Azure Application Insights for monitoring

## Architecture

```
YouTube Video → Video Indexer → Transcript/OCR → RAG Analysis → Compliance Report
                        ↓
                  Azure AI Search (Knowledge Base)
                        ↓
                  Azure OpenAI (LLM + Embeddings)
```

## Prerequisites

- Python 3.13+
- uv (Python package manager)
- Azure subscription with:
  - Video Indexer account
  - OpenAI service (GPT-4o, text-embedding-3-small)
  - AI Search service
  - Application Insights (optional)

## Installation

1. Clone the repository:
```bash
cd ComplainceQAPipeline
```

2. Install dependencies using uv:
```bash
uv sync
```

## Configuration

Create a `.env` file in the project root with the following variables:

```bash
# Azure Storage Configuration
AZURE_STORAGE_CONNECTION_STRING="DefaultEndpointsProtocol=https;AccountName=...;..."

# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY="your-openai-api-key"
AZURE_OPENAI_ENDPOINT="https://your-openai-endpoint.cognitiveservices.azure.com/"
AZURE_OPENAI_API_VERSION="2024-12-01-preview"
AZURE_OPENAI_CHAT_DEPLOYMENT="gpt-4o"
AZURE_OPENAI_EMBEDDING_DEPLOYMENT="text-embedding-3-small"

# Azure AI Search Configuration
AZURE_SEARCH_ENDPOINT="https://your-search-service.search.windows.net"
AZURE_SEARCH_API_KEY="your-search-api-key"
AZURE_SEARCH_INDEX_NAME="brand-compliance-rules"

# Azure Video Indexer Configuration
AZURE_VI_NAME="your-video-indexer-name"
AZURE_VI_LOCATION="eastus"
AZURE_VI_ACCOUNT_ID="your-account-id"
AZURE_SUBSCRIPTION_ID="your-subscription-id"
AZURE_RESOURCE_GROUP="your-resource-group"

# Azure Monitoring (Optional)
APPLICATION_INSIGHTS_CONNECTION_STRING="InstrumentationKey=...;..."

# Azure Authentication
AZURE_CLIENT_ID="your-client-id"
AZURE_TENANT_ID="your-tenant-id"
AZURE_CLIENT_SECRET="your-client-secret"

# LangSmith (Optional - for tracing)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT="https://api.smith.langchain.com"
LANGCHAIN_API_KEY="your-langsmith-api-key"
LANGCHAIN_PROJECT="brand-guardian-prod"
```

## Setup Knowledge Base

Before running audits, you must index your compliance rules:

1. Place PDF documents containing compliance rules in `backend/data/`
2. Run the indexing script:
```bash
uv run python backend/scripts/index_documents.py
```

This will:
- Read PDF files from `backend/data/`
- Split them into chunks
- Generate embeddings using Azure OpenAI
- Upload to Azure AI Search index

## Running the Application

### CLI Mode

Run a single video audit:

```bash
uv run python main.py
```

The default video URL is configured in `main.py`. Modify the `video_url` in the `run_cli_simulation()` function to audit different videos.

### API Mode

Start the FastAPI server:

```bash
uv run uvicorn backend.src.api.server:app --reload
```

The API will be available at `http://localhost:8000`

#### API Endpoints

**Audit a Video**
```bash
POST /audit
Content-Type: application/json

{
  "video_url": "https://youtu.be/dT7S75eYhcQ"
}
```

Response:
```json
{
  "session_id": "uuid",
  "video_id": "vid_abc123",
  "status": "PASS|FAIL",
  "final_report": "Summary of findings...",
  "compliance_results": [
    {
      "category": "Claim Validation",
      "severity": "CRITICAL",
      "description": "Explanation of violation..."
    }
  ]
}
```

**Health Check**
```bash
GET /health
```

**API Documentation**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
ComplainceQAPipeline/
├── backend/
│   ├── data/                      # PDF compliance rules
│   ├── scripts/
│   │   └── index_documents.py     # Knowledge base indexing
│   └── src/
│       ├── api/
│       │   ├── server.py          # FastAPI server
│       │   └── telemetry.py       # Azure monitoring
│       ├── graph/
│       │   ├── nodes.py           # LangGraph nodes
│       │   ├── state.py           # State schema
│       │   └── workflow.py        # Workflow definition
│       └── services/
│           └── video_indexer.py   # Azure Video Indexer service
├── main.py                        # CLI entry point
├── pyproject.toml                 # Dependencies
└── .env                           # Environment variables
```

## Workflow

The compliance audit follows this workflow:

1. **Video Indexer Node**
   - Downloads YouTube video
   - Uploads to Azure Video Indexer
   - Waits for processing completion
   - Extracts transcript and OCR text

2. **Compliance Auditor Node**
   - Retrieves relevant compliance rules from knowledge base
   - Uses LLM to analyze transcript and OCR against rules
   - Identifies violations and generates report

## Troubleshooting

### Video Upload Fails (400 Bad Request)
- Ensure the video file is being sent as multipart/form-data
- Check Azure Video Indexer account permissions

### Video Processing Stuck
- Video processing typically takes 1-3 minutes for a 30-second video
- Check Azure Video Indexer quotas and limits

### Empty Compliance Results
- Ensure knowledge base is indexed with `index_documents.py`
- Check Azure AI Search index has documents
- Verify Azure OpenAI embeddings are working

### Import Errors
- Run `uv sync` to ensure all dependencies are installed
- Check Python version (requires 3.13+)

### API Server Won't Start
- Verify all environment variables are set
- Check Azure credentials are valid
- Ensure required Azure services are provisioned

## Development

### Adding New Compliance Rules
1. Add PDF documents to `backend/data/`
2. Re-run the indexing script
3. Rules are automatically picked up in next audit

### Monitoring
- Azure Application Insights tracks API requests, errors, and performance
- LangSmith provides LLM tracing (if configured)

## License

Proprietary - Brand Guardian Project
