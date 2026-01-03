"""
CulinaryAI - Streamlit Web Application

A culinary assistant that helps users find or create recipes based on their preferences
and available ingredients using AI-powered search and generation.
"""

import streamlit as st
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

# App title and description
st.title("👨‍🍳 CulinaryAI - Your Personal Chef Assistant")
st.markdown("""
Welcome to CulinaryAI! Describe the recipe you're looking for and optionally list ingredients you have available.
I'll either find a matching recipe from my collection or create a unique one just for you!
""")

# Sidebar for instructions and stats
with st.sidebar:
    st.header("📋 How to use:")
    st.markdown("""
    1. Describe the recipe you want (e.g., "vegetarian pasta with tomatoes")
    2. Optionally list ingredients you have (comma-separated)
    3. Click "Find Recipe" 
    4. I'll search my database or create a custom recipe for you!
    """)
    
    # st.header("📊 Database Stats")
    # if st.button("Refresh Stats"):
    #     stats = st.session_state.recipe_system.get_stats()
    #     st.metric("Total Recipes", stats["total_recipes"])
    # else:
        # Show initial stats
        # stats = st.session_state.recipe_system.get_stats()
        # st.metric("Total Recipes", stats["total_recipes"])
    
    if st.button("Reset Conversation"):
        st.session_state.recipe_system.reset_conversation()
        st.session_state.conversation_history = []
        st.session_state.current_recipe = None
        st.rerun()

# Main input section
col1, col2 = st.columns(2)

with col1:
    recipe_description = st.text_area(
        "What kind of recipe are you looking for?",
        placeholder="e.g., 'a healthy chicken curry', 'quick breakfast ideas', 'vegan dessert', etc.",
        height=100
    )

with col2:
    ingredients_input = st.text_input(
        "Optional: Ingredients you have available",
        placeholder="e.g., chicken, tomatoes, onions, garlic (comma-separated)"
    )

# Parse ingredients if provided
ingredients = []
if ingredients_input:
    ingredients = [ing.strip() for ing in ingredients_input.split(",") if ing.strip()]

# Combine description and ingredients for the query
if ingredients:
    user_query = f"{recipe_description}. I have these ingredients available: {', '.join(ingredients)}"
else:
    user_query = recipe_description

# Button to submit the request
submit_button = st.button(
    "👨‍🍳 Find or Create Recipe", 
    type="primary",
    use_container_width=True,
    disabled=not recipe_description.strip()
)

# Handle recipe request
if submit_button:
    if recipe_description.strip():
        # Display loading state
        with st.spinner("👨‍🍳 Chef Claude is thinking of a delicious recipe for you..."):
            try:
                # Get response from the recipe system
                response = st.session_state.recipe_system.chat(user_query)
                
                # Store in conversation history
                st.session_state.conversation_history.append({
                    "query": user_query,
                    "response": response
                })
                
                # Display the response
                st.success("Here's a recipe just for you!")
                
                # Display the recipe with proper formatting
                st.markdown("### 📖 Recipe")
                st.markdown(response)
                
                # Store the current recipe for potential future reference
                st.session_state.current_recipe = response
                
            except Exception as e:
                st.error(f"❌ Sorry, I encountered an error: {str(e)}")
                st.info("Please try again with a different request.")

# Display conversation history
if st.session_state.conversation_history:
    st.markdown("---")
    st.header("📝 Recent Requests")
    
    # Show the most recent conversation
    latest = st.session_state.conversation_history[-1]
    with st.expander("Latest Request", expanded=True):
        st.markdown(f"**You asked:** {latest['query']}")
        st.markdown("### **Chef's Response:**")
        st.markdown(latest['response'])

# Add footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>👨‍🍳 CulinaryAI - Your AI-powered chef assistant</p>
    <p>Powered by advanced AI to help you discover and create amazing recipes!</p>
</div>
""", unsafe_allow_html=True)


# if __name__ == "__main__":
#     uvicorn.run(app, loop="asyncio")