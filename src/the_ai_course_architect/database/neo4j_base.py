from langchain_neo4j import Neo4jGraph
from dotenv import load_dotenv
import os
import logging


load_dotenv()  


def create_subject_graph(subject_name, modules_list):
    """
    Create a Neo4j graph with a subject and its modules

    Args:
        subject_name (str): The main subject name
        modules_list (list): List of module names
    """
    # Prepare data structures
    modules = [
        {"module": module} for module in modules_list
    ]

    # Initialize Neo4j connection
    graph = Neo4jGraph(
        url=os.getenv("NEO4J_URI"),
        username=os.getenv("NEO4J_USERNAME"),
        password=os.getenv("NEO4J_PASSWORD"),
    )

    # Clear existing data
    graph.query("MATCH (n) DETACH DELETE n")

    # Create the main subject node
    graph.query("""
        MERGE (s:Subject {subject: $subject})
    """, {"subject": subject_name})

    # Create module nodes and relationships
    graph.query("""
        UNWIND $modules AS module
        MATCH (s:Subject {subject: $subject})
        MERGE (m:Module {module: module.module})
        MERGE (s)-[:HAS_MODULE]->(m)
    """, {"subject": subject_name, "modules": modules})

    # Refresh schema
    graph.refresh_schema()

    # Display database schema information (useful for debugging)
    logging.info("DB Schema (for your awareness):")
    schema_text = graph.schema or ""
    logging.info(schema_text)

    logging.info(f"\nSuccessfully created graph for subject: '{subject_name}'")
    logging.info(f"Number of modules: {len(modules_list)}")

    return graph

