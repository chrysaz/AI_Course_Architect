import pytest
from unittest.mock import patch, MagicMock
from the_ai_course_architect.agents.deconstructor import DeconstructorAgent, extract_subject_and_modules
from the_ai_course_architect.agents.librarian import LibrarianAgent
from the_ai_course_architect.agents.professor import ProfessorAgent
from the_ai_course_architect.utils.utils import get_llm
import wikipedia


def test_deconstructor_successful_extraction():
    """Test successful subject and module extraction using real OpenAI LLM"""
    # Test extraction with real LLM
    agent = DeconstructorAgent()
    result = agent.extract_subject_and_modules("Machine Learning")
    
    # Assertions - since we're using real LLM, we check for general structure
    assert result is not None
    assert "subject" in result
    assert "modules" in result
    assert isinstance(result["modules"], list)
    assert len(result["modules"]) > 0
    
    # Test with a simpler subject to ensure consistent results
    result2 = agent.extract_subject_and_modules("Mathematics")
    assert result2 is not None
    assert "subject" in result2
    assert "modules" in result2
    assert isinstance(result2["modules"], list)
    
    # Test backward compatibility function
    result3 = extract_subject_and_modules("Physics")
    assert result3 is not None
    assert "subject" in result3
    assert "modules" in result3


def test_librarian_content_search_and_lesson_creation():
    """Test Wikipedia content search and lesson creation with various scenarios"""
    with patch('the_ai_course_architect.agents.librarian.Neo4jGraph') as mock_neo4j:
        agent = LibrarianAgent()
        
        # Test get_modules
        mock_modules = [
            {'m.module': 'Supervised Learning'},
            {'m.module': 'Deep Learning'}
        ]
        agent.graph.query.return_value = mock_modules
        result = agent.get_modules()
        assert result == mock_modules
        
        # Test successful Wikipedia search
        with patch('the_ai_course_architect.agents.librarian.wikipedia') as mock_wiki:
            mock_wiki.summary.side_effect = [
                "Supervised learning content...",
                "Deep learning content..."
            ]
            
            modules = [
                {'m.module': 'Supervised Learning'},
                {'m.module': 'Deep Learning'}
            ]
            result = agent.search_content(modules)
            
            assert len(result) == 2
            assert result[0]['content'] == "Supervised learning content..."
            assert result[1]['content'] == "Deep learning content..."
        
        # Test Wikipedia page not found
        with patch('the_ai_course_architect.agents.librarian.wikipedia') as mock_wiki:
            mock_wiki.summary.side_effect = wikipedia.exceptions.PageError("Not found")
            mock_wiki.exceptions = wikipedia.exceptions
            
            modules = [{'m.module': 'Nonexistent'}]
            result = agent.search_content(modules)
            assert result[0]['content'] is None
        
        # Test lesson creation
        content = [{'m.module': 'Test Module', 'content': 'Test content'}]
        agent.create_lessons(content)
        agent.graph.query.assert_called()


def test_professor_data_retrieval_and_content_generation():
    """Test professor data retrieval from Neo4j and content generation using real OpenAI LLM"""
    with patch('the_ai_course_architect.agents.professor.Neo4jGraph') as mock_neo4j, \
         patch('the_ai_course_architect.agents.professor.GraphCypherQAChain') as mock_cypher_chain:
        
        agent = ProfessorAgent()
        
        # Mock the query_chain.invoke() response
        mock_query_response = {
            "result": """
=== SUBJECT: Data Science ===

--- MODULE: Statistics ---

Lesson Title: Lesson: Statistics
Lesson Content: Statistics is the study of data collection, analysis, interpretation, and presentation.

--- MODULE: Machine Learning ---

(Module 'Machine Learning' has no lessons yet)
"""
        }
        agent.query_chain.invoke.return_value = mock_query_response
        
        # Test successful data retrieval
        result = agent.get_raw_data()
        assert 'SUBJECT: Data Science' in result
        assert 'MODULE: Statistics' in result
        assert 'MODULE: Machine Learning' in result
        assert 'Lesson Title: Lesson: Statistics' in result
        assert '(Module \'Machine Learning\' has no lessons yet)' in result
        
        # Test with string response instead of dict
        agent.query_chain.invoke.return_value = "Direct string response with Data Science content"
        result = agent.get_raw_data()
        assert "Data Science content" in result
        
        # Test content generation with real LLM
        sample_raw_data = """
=== SUBJECT: Mathematics ===

--- MODULE: Algebra ---

Lesson Title: Lesson: Algebra
Lesson Content: Algebra is a branch of mathematics dealing with symbols and the rules for manipulating those symbols.
"""
        
        result = agent.generate_content(sample_raw_data)
        
        # Assertions for real LLM response - check for general educational content structure
        assert result is not None
        assert len(result) > 50  # Should be substantial content
        assert isinstance(result, str)
        
        # Test full pipeline with mocked data retrieval but real content generation
        agent.query_chain.invoke.return_value = {"result": sample_raw_data}
        final_result = agent.run()
        assert final_result is not None
        assert len(final_result) > 50
        
        # Test pipeline with no data
        agent.query_chain.invoke.return_value = {"result": ""}
        result = agent.run()
        assert result is None