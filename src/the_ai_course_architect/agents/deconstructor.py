
from the_ai_course_architect.utils.utils import get_llm
import json, logging, re
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, List

load_dotenv()


class DeconstructorState(TypedDict):
    """State class for the Deconstructor LangGraph"""
    subject_input: str
    subject: Optional[str]
    modules: Optional[List[str]]


class DeconstructorAgent:
    """
    DeconstructorAgent using LangGraph with a single node
    
    Extracts subject and modules from user input using LLM with retry logic
    """
    
    def __init__(self):
        self.llm = get_llm()
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph with a single deconstruction node"""
        workflow = StateGraph(DeconstructorState)
        
        # Add the single deconstruction node
        workflow.add_node("deconstruct", self._deconstruct_node)
        
        # Set entry point and end
        workflow.set_entry_point("deconstruct")
        workflow.add_edge("deconstruct", END)
        
        return workflow.compile()
    
    def _deconstruct_node(self, state: DeconstructorState) -> DeconstructorState:
        """
        Single node that performs subject deconstruction with retry logic
        
        Args:
            state: Current state containing subject_input
            
        Returns:
            Updated state with subject and modules
        """
        subject_input = state["subject_input"]
        
        system_message = """
You are an expert educational content designer. 
Your task is to deconstruct a user input on a specific subject and its
core modules. Each module should represent a fundamental aspect of the main subject, ensuring
comprehensive coverage of the subject matter. The modules should be distinct yet interconnected,
reflecting the multifaceted nature of the main subject. Your goal is to create a structured outline
that facilitates a deep understanding of the subject, making it easier for learners to grasp complex
concepts through a systematic breakdown. Return only the module names. Do not number them, or add
any extra info. You should return the output in JSON format as shown below:
{
    "subject": "Main Subject",
    "modules": ["Module 1", "Module 2", "Module 3"]
}
Ensure that the modules are relevant, well-defined, and cover the breadth of the main subject effectively.
"""

        human_message = f"""
Deconstruct the following subject into its core modules:
Subject: {{"subject": "{subject_input}"}}
"""

        messages = [
            SystemMessage(content=system_message),
            HumanMessage(content=human_message)
        ]

        # Retry logic for JSON parsing (up to 3 attempts)
        for attempt in range(3):
            try:
                # Get the response from the LLM
                response = self.llm.invoke(messages)
                content = response.content

                # Extract JSON from the content using regex
                json_match = re.search(r'\{.*\}', content, re.DOTALL)

                if json_match:
                    json_str = json_match.group()
                    # Parse the JSON string into a Python dictionary
                    result_dict = json.loads(json_str)
                    
                    # Update state with extracted data
                    state["subject"] = result_dict.get("subject")
                    state["modules"] = result_dict.get("modules")
                    
                    logging.info(f"Successfully extracted subject and modules on attempt {attempt + 1}")
                    return state
                else:
                    logging.warning(f"No JSON found in response on attempt {attempt + 1}")
                    if attempt == 2:  # Last attempt
                        raise ValueError("No JSON found in LLM response after 3 attempts")
                    
            except json.JSONDecodeError as e:
                logging.error(f"JSON parsing error on attempt {attempt + 1}: {e}")
                if attempt == 2:  # Last attempt
                    raise ValueError(f"Failed to parse JSON after 3 attempts: {e}")
            except Exception as e:
                logging.error(f"Unexpected error on attempt {attempt + 1}: {e}")
                if attempt == 2:  # Last attempt
                    raise e
        
        return state["subject"], state["modules"]
    
    def extract_subject_and_modules(self, subject_input: str) -> dict:
        """
        Extract subject and modules using LangGraph
        
        Args:
            subject_input (str): The input subject to deconstruct
        
        Returns:
            dict: Dictionary with 'subject' and 'modules' keys
        """
        # Initialize state
        initial_state = DeconstructorState(
            subject_input=subject_input,
            subject=None,
            modules=None
        )
        
        try:
            # Run the graph
            final_state = self.graph.invoke(initial_state)
            
            # Return in the same format as the original function
            return {
                "subject": final_state["subject"],
                "modules": final_state["modules"]
            }
        except Exception as e:
            logging.error(f"Error in deconstruction process: {e}")
            return None


# Backward compatibility function
def extract_subject_and_modules(subject_input: str) -> dict:
    """
    Backward compatibility wrapper for the original function
    
    Args:
        subject_input (str): The input subject to deconstruct
    
    Returns:
        dict: Dictionary with 'subject' and 'modules' keys
    """
    agent = DeconstructorAgent()
    return agent.extract_subject_and_modules(subject_input)

