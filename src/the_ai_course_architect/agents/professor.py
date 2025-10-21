from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv
import os
import logging
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional
from the_ai_course_architect.utils.utils import get_llm

load_dotenv()

# --- Define the state for LangGraph ---
class ProfessorState(TypedDict):
    raw_data: Optional[str]
    generated_content: Optional[str]


class ProfessorAgent:
    """
    ProfessorAgent (LangGraph version)
    ----------------------------------
    - Fetches lesson data from Neo4j
    - Generates structured course content with an LLM
    - Optionally displays or stores the result
    """

    def __init__(self):
        # Setup Neo4j + LLM
        self.graph = Neo4jGraph(
            url=os.getenv("NEO4J_URI"),
            username=os.getenv("NEO4J_USERNAME"),
            password=os.getenv("NEO4J_PASSWORD"),
        )
        self.llm = get_llm()

        # Prompt template
        self.prompt_template = ChatPromptTemplate.from_template("""
You are the "Professor" agent — an expert educator and instructional designer.

You will be given a dump of lesson data extracted from a Neo4j knowledge graph.
This data may contain lesson subjects, modules, raw descriptions, and relationships.

Your task:
1. Analyze the provided data. It is all related to a single course subject. 
2. For each module, generate structured educational content with the following sections:

### Course subject: [Subject Title]

### Module: [Module Name]

#### Module Explanation
A clear, detailed explanation (500–800 words) of the module topic.

#### Video Script
A conversational script (3–5 minutes) for a narrated video explaining the module.

#### Quiz
5 multiple-choice questions with:
- Options (A–D)
- ✓ Marked correct answer
- Brief explanation for the correct answer

If multiple modules are present, repeat this format for ALL MODULES.

---

**Input Data:**
{raw_data}

Now, generate the content in Markdown format.
""")

        # Build the LangGraph pipeline
        self.workflow = self._build_graph()

    # --- LangGraph Node Functions ---
    def _fetch_graph_data(self, state: ProfessorState) -> ProfessorState:
        """Node: Fetch educational graph data from Neo4j."""
        query_chain = GraphCypherQAChain.from_llm(
            llm=self.llm,
            graph=self.graph,
            verbose=False,
            allow_dangerous_requests=True
        )

        query = (
            "Return ALL information in the graph that is relevant to the subject, its modules, "
            "the raw data and their relationships. Include all relationships and details that "
            "could help generate educational content."
        )

        response = query_chain.invoke(query)
        text = response["result"] if isinstance(response, dict) and "result" in response else str(response)

        logging.info("Raw data fetched from Neo4j.")
        return {"raw_data": text}

    def _generate_course_content(self, state: ProfessorState) -> ProfessorState:
        """Node: Generate structured educational content."""
        chain = RunnablePassthrough() | self.prompt_template | self.llm
        result = chain.invoke({"raw_data": state["raw_data"]})
        output = result.content if hasattr(result, "content") else str(result)

        logging.info("Course content generated.")
        return {"generated_content": output}

    def _display_output(self, state: ProfessorState) -> ProfessorState:
        """Node: Display final generated content."""
        print("\n--- GENERATED COURSE CONTENT ---\n")
        print(state["generated_content"])
        print("\nDone!")
        return state

    # --- Build the LangGraph ---
    def _build_graph(self):
        """Define the graph pipeline."""
        graph = StateGraph(ProfessorState)

        # Add nodes
        graph.add_node("fetch_data", self._fetch_graph_data)
        graph.add_node("generate_content", self._generate_course_content)
        graph.add_node("display", self._display_output)

        # Define transitions
        graph.set_entry_point("fetch_data")
        graph.add_edge("fetch_data", "generate_content")
        graph.add_edge("generate_content", "display")
        graph.add_edge("display", END)

        return graph.compile()

    # --- Run function ---
    def run(self):
        """Execute the LangGraph pipeline."""
        logging.basicConfig(level=logging.INFO)
        print("Running ProfessorAgent workflow...\n")

        result = self.workflow.invoke({})
        print("\nWorkflow completed.\n")

        # --- Save outputs (overwrite old ones) ---
        os.makedirs("outputs", exist_ok=True)
        with open("outputs/raw_data.txt", "w", encoding="utf-8") as f:
            f.write(result.get("raw_data", ""))

        with open("outputs/generated_content.txt", "w", encoding="utf-8") as f:
            f.write(result.get("generated_content", ""))

        print("📂 Saved new outputs to /outputs/")
        
        return result["generated_content"]


# --- Entry Point ---
if __name__ == "__main__":
    professor = ProfessorAgent()
    content = professor.run()
    print(content)
