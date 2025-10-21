# chainlit run src\the_ai_course_architect\app.py
import chainlit as cl
import asyncio
from the_ai_course_architect.agents.base_builder import build_base_graph
from the_ai_course_architect.agents.librarian import LibrarianAgent
from the_ai_course_architect.agents.professor import ProfessorAgent
from the_ai_course_architect.agents.evaluation import evaluate_faithfulness

@cl.on_chat_start
async def start():
    # Send a welcome message when chat starts
    await cl.Message(
        content="Hello! I am your educational content assistant. Please provide a subject" \
        " you'd like me to analyze and break down into modules."
    ).send()

async def run_with_heartbeat(func, step, message):
    """Run a function in a thread while sending periodic updates"""
    loop = asyncio.get_event_loop()
    
    # Run the blocking function in a thread pool
    task = loop.run_in_executor(None, func)
    
    # Send heartbeat updates every 5 seconds
    dots = ""
    while not task.done():
        dots = "." if len(dots) >= 3 else dots + "."
        step.output = f"{message}{dots}"
        await step.update()
        await asyncio.sleep(5)
    
    # Get the result
    return await task

@cl.on_message
async def handle_message(message: cl.Message):
    user_input = message.content.strip()

    # Create a step to keep connection alive during long operations
    async with cl.Step(name="Processing Request") as step:
        step.output = "🔨 Building base graph..."
        await step.update()
        await run_with_heartbeat(
            lambda: build_base_graph(user_input),
            step,
            "🔨 Building base graph"
        )
        
        step.output = "📚 Librarian agent is analyzing the content..."
        await step.update()
        librarian = LibrarianAgent()
        await run_with_heartbeat(
            librarian.run,
            step,
            "📚 Librarian agent is analyzing the content"
        )
        
        step.output = "👨‍🏫 Professor agent is creating the educational plan..."
        await step.update()
        professor = ProfessorAgent()
        final_plan = await run_with_heartbeat(
            professor.run,
            step,
            "👨‍🏫 Professor agent is creating the educational plan"
        )
        
        step.output = "✅ Processing complete!"
        await step.update()
    
    # Send the final plan as a new message
    await cl.Message(
        content=f"Here is the generated educational content plan:\n\n{final_plan}"
    ).send()

    # Evaluate faithfulness
    async with cl.Step(name="Evaluating Faithfulness") as eval_step:
        eval_step.output = "🔍 Evaluating the faithfulness of the generated content..."
        await eval_step.update()
        faithfulness = await run_with_heartbeat(
            evaluate_faithfulness,
            eval_step,
            "🔍 Evaluating the faithfulness of the generated content"
        )
    
    await cl.Message(
        content=f"{faithfulness}"
    ).send()
