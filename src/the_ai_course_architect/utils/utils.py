import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, AzureChatOpenAI
import logging
from logging.handlers import RotatingFileHandler


load_dotenv()

def get_llm():
	return ChatOpenAI(
		    model_name=os.getenv("OPENAI_MODEL"), 
		    openai_api_base=os.getenv("OPENAI_ENDPOINT"),
		    openai_api_key=os.getenv("OPENAI_API_KEY"),
		    temperature=0)
		    
		    
def get_azure_llm():
	return AzureChatOpenAI(
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
        model=os.getenv("AZURE_OPENAI_MODEL"),
        api_version=os.getenv("OPENAI_API_VERSION" ),
        temperature=0,
        max_tokens=200
        )
            

def setup_logger():
	logging.basicConfig(
	    level=logging.INFO, filename="logfile", filemode="w",
	    format="%(asctime)s - %(levelname)s - %(message)s"
	)
	
def setup_logger_rotating():
    # Create a rotating file handler
    handler = RotatingFileHandler(
        "logfile",              # base log filename
        maxBytes=1024,          # rotate after file reaches 1 KB
        backupCount=3           # keep up to 3 backups (logfile.1, logfile.2, logfile.3)
    )

    # Define log format
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)

    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Avoid adding multiple handlers if setup_logger() is called more than once
    if not logger.handlers:
        logger.addHandler(handler)

