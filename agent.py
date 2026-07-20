import os
from dataclasses import dataclass

from dotenv import load_dotenv
from minsearch import Index
import logfire
from pydantic_ai import Agent, RunContext

# Load environment variables automatically
# Ensure your .env file contains: GEMINI_API_KEY=your_actual_key
load_dotenv()
logfire.configure()
logfire.instrument_pydantic_ai()

# --------------------------------------------------------------------------- #
# Instructions
# --------------------------------------------------------------------------- #

# The system prompt: the agent's role and behavior. This tells the model
# it's a course teaching assistant, how to use the search tool, and what to
# do with off-topic questions. It's the same prompt we used in Module 1.
INSTRUCTIONS = """
You're a course teaching assistant.
You're given a question from a course student and your task is to answer it.

If you want to look up information, use the search function. 
Use as many keywords from the user question as possible when making first requests.

Make multiple searches. First perform search, analyze the results 
and then perform more searches. 

The question has to be about the course or its logistics, offtopic questions 
shouldn't be answered. If the search returns nothing, it's likely an off-topic question.
If you can't answer the question using FAQ, don't do it yourself. Only use the 
facts from the FAQ database.

At the end, ask if there are other areas that the user wants to explore.
""".strip()


# --------------------------------------------------------------------------- #
# Dependencies
# --------------------------------------------------------------------------- #

# Pydantic AI uses a dependency container: the objects the agent's tools need
# at runtime. Here the only dependency is the minsearch index. When we run the
# agent we pass deps=SearchDeps(index=...), and tools access it via ctx.deps.
@dataclass
class SearchDeps:
    index: Index


# --------------------------------------------------------------------------- #
# The agent
# --------------------------------------------------------------------------- #

# We swapped out the OpenAI string for Gemini 2.5 Flash here.
# pydantic_ai will automatically detect this and use the appropriate API payload.
faq_agent = Agent(
    'google:gemini-2.5-flash',
    deps_type=SearchDeps,
    instructions=INSTRUCTIONS,
)


# --------------------------------------------------------------------------- #
# The search tool
# --------------------------------------------------------------------------- #

@faq_agent.tool
def search(ctx: RunContext[SearchDeps], query: str) -> str:
    """Search the FAQ database for entries matching the given query."""
    boost_dict = {'question': 3.0, 'section': 0.5}
    filter_dict = {'course': 'llm-zoomcamp'}

    # ctx.deps.index is the minsearch index we injected via SearchDeps
    results = ctx.deps.index.search(
        query,
        num_results=5,
        boost_dict=boost_dict,
        filter_dict=filter_dict
    )

    return results