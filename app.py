"""
CulinaryAI - Streamlit Web Application

A culinary assistant that helps users find or create recipes based on their preferences
and available ingredients using AI-powered search and generation.
"""

import streamlit as st
import time
from src.recipe_agent import RecipeSystem
# import asyncio
# import nest_asyncio

# # Apply nest_asyncio to handle async operations in Streamlit
# nest_asyncio.apply()

# Page configuration
st.set_page_config(
    page_title="CulinaryAI - Your Personal Chef Assistant",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "recipe_system" not in st.session_state:
    st.session_state.recipe_system = RecipeSystem()
    
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
    
if "current_recipe" not in st.session_state:
    st.session_state.current_recipe = None

if "pending_task_id" not in st.session_state:
    st.session_state.pending_task_id = None
    
if "new_recipes" not in st.session_state:
    st.session_state.new_recipes = []

# App title and description
st.title("👨‍🍳 CulinaryAI - Your Personal Chef Assistant")
st.markdown("""
Welcome to CulinaryAI! Describe the recipe you're looking for and I'll either find a matching recipe from my collection, create a unique one just for you, or start a search on the web!
""")

# Sidebar
with st.sidebar:
    st.header("📋 How to use:")
    st.markdown("""
    1. Describe the recipe you want.
    2. Click "Find or Create Recipe".
    3. If I start a web search, a status box will appear. Use it to check for new recipes.
    """)
    
    if st.button("Reset Conversation"):
        st.session_state.recipe_system.reset_conversation()
        st.session_state.conversation_history = []
        st.session_state.current_recipe = None
        st.session_state.pending_task_id = None
        st.session_state.new_recipes = []
        st.rerun()

# --- Main Input Section ---
recipe_description = st.text_area(
    "What kind of recipe are you looking for?",
    placeholder="e.g., 'a healthy chicken curry', 'quick breakfast ideas', 'vegan dessert', etc.",
    height=100
)

# Button to submit the request
if st.button("👨‍🍳 Find or Create Recipe", type="primary", use_container_width=True, disabled=not recipe_description.strip()):
    with st.spinner("👨‍🍳 Chef is thinking..."):
        try:
            # The chat method now returns a dictionary
            response_data = st.session_state.recipe_system.chat(recipe_description)
            text_response = response_data.get("response", "I'm not sure what to say!")
            task_id = response_data.get("task_id")

            # Store conversation
            st.session_state.conversation_history.append({
                "query": recipe_description,
                "response": text_response
            })
            
            # If a web search was started, store the task ID
            if task_id:
                st.session_state.pending_task_id = task_id
            
            st.session_state.current_recipe = text_response
            st.rerun() # Rerun to update the UI immediately

        except Exception as e:
            st.error(f"❌ Sorry, I encountered an error: {str(e)}")

# --- Pending Task Status Section ---
if st.session_state.pending_task_id:
    with st.status("🕵️‍♂️ A web search is in progress...", expanded=True):
        st.write(f"Task ID: `{st.session_state.pending_task_id}`")
        st.write("Our worker is searching the web for new recipes. Check back in a moment!")
        
        if st.button("Check for new recipes"):
            task_results = st.session_state.recipe_system.get_task_results(st.session_state.pending_task_id)
            if task_results and task_results["status"] == "completed":
                st.success("🎉 Web search complete! Found new recipes.")
                st.session_state.new_recipes = task_results["recipes"]
                st.session_state.pending_task_id = None
                time.sleep(1) # Brief pause before rerunning
                st.rerun()
            elif task_results and task_results["status"] in ["pending", "processing"]:
                st.info("Still searching... Please try again in a few seconds.")
            else:
                st.error("The search task failed or could not be found.")
                st.session_state.pending_task_id = None

# --- New Recipes Display Section ---
if st.session_state.new_recipes:
    st.markdown("---")
    st.header("✨ Fresh from the Web!")
    
    for recipe in st.session_state.new_recipes:
        with st.container(border=True):
            if recipe.get("images"):
                st.image(recipe["images"][0], use_column_width=True)
            st.subheader(recipe.get("title", "Untitled Recipe"))
            st.markdown(f"**Source:** {recipe.get('source_url', 'N/A')}")
            with st.expander("Show Details"):
                st.markdown(f"**Description:** {recipe.get('description', 'No description.')}")
                st.markdown("**Ingredients:**")
                for ing in recipe.get("ingredients", []):
                    st.markdown(f"- {ing}")
                st.markdown("**Instructions:**")
                for i, step in enumerate(recipe.get("instructions", []), 1):
                    st.markdown(f"{i}. {step}")

    if st.button("Clear new recipes"):
        st.session_state.new_recipes = []
        st.rerun()

# --- Conversation History Section ---
if st.session_state.conversation_history:
    st.markdown("---")
    st.header("📝 Recent Conversation")
    
    latest = st.session_state.conversation_history[-1]
    with st.expander("Latest Request", expanded=True):
        st.markdown(f"**You asked:** {latest['query']}")
        st.markdown("**Chef's Response:**")
        st.markdown(latest['response'])

# --- Footer ---
st.markdown("---")
st.markdown("<div style='text-align: center; color: gray;'>👨‍🍳 CulinaryAI</div>", unsafe_allow_html=True)