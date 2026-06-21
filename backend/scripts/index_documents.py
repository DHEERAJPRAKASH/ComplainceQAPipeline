import os
import glob
import logging
from dotenv import load_dotenv
load_dotenv(override=True)

# Document Loaders and Splitters
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Azure Components Import
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("indexer")

def index_docs():
    '''
    Reads the PDFs, Chunk them and Upload them to Azure AI Search
    '''

    # Define paths, we look for the data folder
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(current_dir, "../../backend/data")
    logger.info(f"Looking for PDFs in: {data_dir}")

    # Check the environment variables
    logger.info("=" * 60)
    logger.info("Environment Congiguration Check: ")
    logger.info(f"AZURE_OPENAI_ENDPOINT: {os.getenv('AZURE_OPENAI_ENDPOINT')}")
    logger.info(f"AZURE_OPENAI_API_KEY: {os.getenv('AZURE_OPENAI_API_KEY')}")    
    logger.info(f"AZURE_OPENAI_EMBEDDING_DEPLOYMENT: {os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT')}")
    logger.info(f"AZURE_SEARCH_ENDPOINT: {os.getenv('AZURE_SEARCH_ENDPOINT')}")
    logger.info(f"AZURE_OPENAI_SEARCH_INDEX_NAME: {os.getenv('AZURE_OPENAI_SEARCH_INDEX_NAME')}")
    logger.info("=" * 60)

    # Validate the required environment variables
    required_vars = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY",
        "AZURE_SEARCH_INDEX_NAME",
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file and ensure all required variables are set.")
        return
    
    # Initialize the embedding model: Turns text into vectors
    try:
        logger.info("Initializing Azure OpenAI Embeddings...")
        embeddings = AzureOpenAIEmbeddings(
            azure_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small"),
            azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key = os.getenv("AZURE_OPENAI_API_KEY"),
            api_version = os.getenv("AZURE_OPENAI_API_VERSION")
        )
        logger.info("Embeddings model initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenAI Embeddings: {e}")
        logger.error("Please check your Azure OpenAI configuration in the .env file.")
        return

    # Initialize the Azure AI Search client
    try:
        logger.info("Initializing Azure AI Search client...")
        vector_store = AzureSearch(
            azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
            azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
            index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
            embedding_function=embeddings.embed_query
        )
        logger.info("Azure AI Search client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Azure AI Search client: {e}")
        logger.error("Please check your Azure AI Search configuration in the .env file.")
        return

    # Find PDF files
    pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {data_dir}. Please place your PDF documents in this directory.")
    logger.info(f"Found {len(pdf_files)} PDF files to process: {[os.path.basename(f) for f in pdf_files]}")

    all_splits = []
    for pdf_file in pdf_files:
        try:
            logger.info(f"Processing {os.path.basename(pdf_file)}...")
            loader = PyPDFLoader(pdf_file)
            pages = loader.load()
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
            )
            splits = text_splitter.split_documents(pages)
            for split in splits:
                split.metadata["source"] = os.path.basename(pdf_file)
            
            all_splits.extend(splits)
            logger.info(f"Processed {os.path.basename(pdf_file)} and created {len(splits)} chunks")
        except Exception as e:
            logger.error(f"Failed to process {os.path.basename(pdf_file)}: {e}")

    # Upload to Azure
    if all_splits:
        logger.info(f"Uploading {len(all_splits)} document chunks to Azure AI Search...")
        try:
            vector_store.add_documents(documents=all_splits)
            logger.info("Successfully uploaded all document chunks to Azure AI Search")
        except Exception as e:
            logger.error(f"Failed to upload document chunks to Azure AI Search: {e}")
            return
    else:
        logger.warning("No document chunks to upload. Please check your PDF files and processing logs.")
        return

if __name__ == "__main__":
    index_docs()
