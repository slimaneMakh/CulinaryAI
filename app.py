"""
CulinaryAI - Streamlit Web Application

A culinary assistant that helps users find or create recipes based on their preferences
and available ingredients using a multi-agent AI system.
"""

import streamlit as st
from src.recipe_agent import CulinaryAISystem

# Page configuration
st.set_page_config(
    page_title="CulinaryAI - Your Personal Chef Assistant",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "recipe_system" not in st.session_state:
    st.session_state.recipe_system = CulinaryAISystem()
    
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
    
if "current_recipe" not in st.session_state:
    st.session_state.current_recipe = None

# App title and description
st.title("👨‍🍳 CulinaryAI - Your Personal Chef Assistant")
st.markdown("""
Welcome to CulinaryAI! Describe the recipe you're looking for, and I'll use my team of AI agents to find or create the perfect recipe for you.
""")

# Sidebar
with st.sidebar:
    st.header("📋 How to use:")
    st.markdown("""
    1. Describe the recipe you want.
    2. Click "Find or Create Recipe".
    3. The AI agents will work together to find the best recipe for you.
    """)
    
    if st.button("Reset Conversation"):
        st.session_state.recipe_system.reset_conversation()
        st.session_state.conversation_history = []
        st.session_state.current_recipe = None
        st.rerun()

# --- Main Input Section ---
recipe_description = st.text_area(
    "What kind of recipe are you looking for?",
    placeholder="e.g., 'a healthy chicken curry', 'quick breakfast ideas', 'vegan dessert', etc.",
    height=100
)

# Button to submit the request
if st.button("👨‍🍳 Find or Create Recipe", type="primary", use_container_width=True, disabled=not recipe_description.strip()):
    with st.spinner("👨‍🍳 The chef and his team are working..."):
        try:
            # The chat method now returns a string response
            text_response = st.session_state.recipe_system.chat(recipe_description)

            # Store conversation
            st.session_state.conversation_history.append({
                "query": recipe_description,
                "response": text_response
            })
            
            st.session_state.current_recipe = text_response
            st.rerun() # Rerun to update the UI immediately

        except Exception as e:
            st.error(f"❌ Sorry, I encountered an error: {str(e)}")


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