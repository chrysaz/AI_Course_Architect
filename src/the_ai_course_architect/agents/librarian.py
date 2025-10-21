import os, logging, wikipedia
from typing import List, Dict, TypedDict
from langchain_neo4j import Neo4jGraph
from langgraph.graph import StateGraph, END
from langchain_core.tools import tool
from dotenv import load_dotenv

load_dotenv()

logging.info("Initializing Librarian")

# Define the state schema
class LibrarianState(TypedDict):
    modules: List[Dict]
    content: List[Dict]
    current_step: str
    error: str

# Initialize Neo4j graph globally for tools
neo4j_graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USERNAME"),
    password=os.getenv("NEO4J_PASSWORD"),
)

# Define tools with Neo4j methods
@tool
def get_modules_tool() -> List[Dict]:
    """
    Get all modules from Neo4j database.
    
    Returns:
        List of module dictionaries from the database
    """
    try:
        res = neo4j_graph.query("""
            MATCH(m:Module) RETURN m.module;
        """)
        logging.info(f"Retrieved {len(res)} modules from database")
        return res
    except Exception as e:
        logging.error(f"Error getting modules: {str(e)}")
        raise

@tool
def search_content_tool(modules: List[Dict]) -> List[Dict]:
    """
    Search Wikipedia content for each module.
    
    Args:
        modules: List of module dictionaries from Neo4j
        
    Returns:
        List of modules with added content from Wikipedia
    """
    for module in modules:
        module_title = module['m.module']
        try:
            content = wikipedia.summary(module_title, sentences=3)
            module['content'] = content
            logging.info(f"Found content for module: {module_title}")
        except wikipedia.exceptions.PageError:
            logging.warning(f"Wikipedia page not found for module: {module_title}. Skipping...")
            module['content'] = None
        except wikipedia.exceptions.DisambiguationError as e:
            logging.warning(f"Multiple pages found for '{module_title}'. Using first option...")
            try:
                content = wikipedia.summary(e.options[0], sentences=20)
                module['content'] = content
            except:
                logging.warning(f"Failed to get content for disambiguation option. Skipping...")
                module['content'] = None
        except Exception as e:
            logging.error(f"Error getting content for module {module_title}: {str(e)}")
            module['content'] = None
    
    return modules

@tool
def create_lessons_tool(content: List[Dict]) -> List[Dict]:
    """
    Create lesson nodes in Neo4j for modules with content.
    
    Args:
        content: List of modules with Wikipedia content
        
    Returns:
        List of modules after lesson creation
    """
    for module in content:
        if module['content'] is not None:
            module_title = module['m.module']
            lesson_content = module['content']
            
            # Create lesson node and relationship
            query = """
            MATCH (m:Module {module: $module_title})
            CREATE (l:Lesson {
                title: $lesson_title,
                content: $lesson_content
            })
            CREATE (m)-[:HAS_LESSON]->(l)
            RETURN l.title as lesson_title
            """
            
            lesson_title = f"Lesson: {module_title}"
            
            try:
                neo4j_graph.query(query, {
                    'module_title': module_title,
                    'lesson_title': lesson_title,
                    'lesson_content': lesson_content
                })
                
                logging.info(f"Successfully created lesson for module: {module_title}")
            except Exception as e:
                logging.error(f"Failed to create lesson for module {module_title}: {str(e)}")
        else:
            logging.info(f"Skipping lesson creation for module '{module['m.module']}' - no content available")
    
    return content

class LibrarianAgent:
    """Agent that orchestrates course content creation using a StateGraph with tools"""
    
    def __init__(self):
        self.workflow_graph = self._create_workflow_graph()

    # Node functions that invoke tools
    def get_modules_node(self, state: LibrarianState) -> LibrarianState:
        """Node to get course modules from Neo4j using the tool"""
        try:
            modules = get_modules_tool.invoke({})
            return {
                **state,
                "modules": modules,
                "current_step": "modules_retrieved"
            }
        except Exception as e:
            return {
                **state,
                "error": f"Error getting modules: {str(e)}",
                "current_step": "error"
            }

    def search_content_node(self, state: LibrarianState) -> LibrarianState:
        """Node to search for content from Wikipedia using the tool"""
        try:
            content = search_content_tool.invoke({"modules": state["modules"]})
            return {
                **state,
                "content": content,
                "current_step": "content_searched"
            }
        except Exception as e:
            return {
                **state,
                "error": f"Error searching content: {str(e)}",
                "current_step": "error"
            }

    def create_lessons_node(self, state: LibrarianState) -> LibrarianState:
        """Node to create lessons in Neo4j using the tool"""
        try:
            lessons = create_lessons_tool.invoke({"content": state["content"]})
            return {
                **state,
                "content": lessons,
                "current_step": "lessons_created"
            }
        except Exception as e:
            return {
                **state,
                "error": f"Error creating lessons: {str(e)}",
                "current_step": "error"
            }

    def _create_workflow_graph(self):
        """Create and configure the librarian StateGraph workflow"""
        workflow = StateGraph(LibrarianState)
        
        # Add nodes
        workflow.add_node("get_modules", self.get_modules_node)
        workflow.add_node("search_content", self.search_content_node)
        workflow.add_node("create_lessons", self.create_lessons_node)
        
        # Define edges: get_modules -> search_content -> create_lessons -> END
        workflow.set_entry_point("get_modules")
        workflow.add_edge("get_modules", "search_content")
        workflow.add_edge("search_content", "create_lessons")
        workflow.add_edge("create_lessons", END)
        
        # Compile the graph
        return workflow.compile()

    def run(self) -> LibrarianState:
        """
        Run the librarian workflow using StateGraph with tools.
        
        Returns:
            Final state with modules, content, and lessons
        """
        initial_state: LibrarianState = {
            "modules": [],
            "content": [],
            "current_step": "initialized",
            "error": ""
        }
        
        logging.info("Starting librarian workflow with tools...")
        
        # Execute the graph
        final_state = self.workflow_graph.invoke(initial_state)
        
        if final_state.get("error"):
            logging.error(f"Workflow ended with error: {final_state['error']}")
        else:
            logging.info(f"Workflow completed successfully. Final step: {final_state['current_step']}")
            logging.info(f"Processed {len(final_state['modules'])} modules")
            logging.info(f"Created lessons for {sum(1 for m in final_state['content'] if m.get('content') is not None)} modules")
        
        return final_state


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    agent = LibrarianAgent()
    result = agent.run()
    
    print("\n=== Workflow Results ===")
    print(f"Current Step: {result['current_step']}")
    print(f"Modules Retrieved: {len(result['modules'])}")
    print(f"Content Items: {len(result['content'])}")
    if result.get('error'):
        print(f"Error: {result['error']}")
    else:
        print("Workflow completed successfully!")