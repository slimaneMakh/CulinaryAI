"""
CulinaryAI Multi-Agent Graph

This module defines the langgraph-based multi-agent system for CulinaryAI.
"""
import operator
from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agents.top_chef_supervisor import create_supervisor_agent
from src.agents.cookbook_tool_agent import cookbook_tools
from src.agents.recipe_scrapper_tool_agent import recipe_scrapper_tools

# Define the state for the graph
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]

# Create the tool nodes
cookbook_tool_node = ToolNode(cookbook_tools)
recipe_scrapper_tool_node = ToolNode(recipe_scrapper_tools)

# Create the supervisor agent
supervisor_agent = create_supervisor_agent()

# Define the supervisor node
def supervisor_node(state):
    return {"messages": supervisor_agent.invoke(state)["messages"]}

# Define the graph
workflow = StateGraph(AgentState)

# Add the nodes
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("cookbook", cookbook_tool_node)
workflow.add_node("recipe_scrapper", recipe_scrapper_tool_node)

# Define the edges
workflow.add_edge("cookbook", "supervisor")
workflow.add_edge("recipe_scrapper", "supervisor")

# Define the conditional edges from the supervisor
def router(state):
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        if last_message.tool_calls[0]['name'] == 'cookbook_agent':
            return "cookbook"
        if last_message.tool_calls[0]['name'] == 'recipe_scrapper_agent':
            return "recipe_scrapper"
    return END

workflow.add_conditional_edges(
    "supervisor",
    router,
    {"cookbook": "cookbook", "recipe_scrapper": "recipe_scrapper", END: END},
)

workflow.set_entry_point("supervisor")

# Compile the graph
culinary_graph = workflow.compile()
