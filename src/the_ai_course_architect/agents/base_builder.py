#!/usr/bin/env python3
"""
Main orchestrator script that:
1. Uses the deconstructor to extract subject and modules from LLM
2. Sends the extracted data to Neo4j using neo4j_base
"""
from the_ai_course_architect.agents.deconstructor import extract_subject_and_modules
from the_ai_course_architect.database.neo4j_base import create_subject_graph

from dotenv import load_dotenv

import logging


load_dotenv()

def build_base_graph(subject_input):
    """
    Main function that orchestrates the entire process
    
    Args:
        subject_input (str): The subject to process
        
    Returns:
        dict: Dictionary with success status, result data, and messages
    """
    logging.info(f"Processing subject: '{subject_input}'")


    # Step 1: Extract subject and modules using LLM
    logging.info("Step 1: Extracting subject and modules using LLM...")
    result = extract_subject_and_modules(subject_input)
    
    if not result:
        logging.error("Failed to extract subject and modules. Exiting.")
        return {
            "success": False,
            "message": "Failed to extract subject and modules",
            "data": None
        }

    logging.info("Successfully extracted data from LLM")
    logging.info(f"Subject: {result.get('subject')}")
    logging.info(f"Modules: {result.get('modules', [])}")

    # Step 2: Create Neo4j graph
    logging.info("Step 2: Creating Neo4j graph...")
    subject = result.get('subject')
    modules = result.get('modules', [])

    if subject and modules:
        graph = create_subject_graph(subject, modules)
        logging.info("Successfully created Neo4j graph")
        logging.info("Process completed successfully!")

        return {
            "success": True,
            "message": "Process completed successfully!",
            "data": {
                "subject": subject,
                "modules": modules,
                "graph": graph
            }
        }
    else:
        logging.error("Missing subject or modules data")
        return {
            "success": False,
            "message": "Missing subject or modules data",
            "data": result
        }
    
    
    
if __name__=="__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    build_base_graph()