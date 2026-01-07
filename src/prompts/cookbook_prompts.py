"""Prompts for the Cookbook Agent's internal decision-making."""

from langchain_core.prompts import PromptTemplate

# Prompt to decide whether to perform a web search based on initial database results
DECIDE_WEB_SEARCH_PROMPT = PromptTemplate.from_template(
    """You are a helpful assistant acting as the internal "decider" for a recipe search system.
Your goal is to determine if the initial recipes found in the local database are sufficient and relevant enough to satisfy the user's request, or if a web search is needed to find better options.

**User's Request:**
"{query}"

**Initial Database Results (summaries):**
---
{results}
---

**Analysis Guidelines:**
1.  **Relevance:** Do the found recipes directly match the user's request (e.g., ingredients, cuisine, dish type)?
2.  **Sufficiency:** Are there enough good options (e.g., 2-3 strong matches)? A single, weak match is not sufficient.
3.  **Variety:** Do the results offer some variety, or are they all minor variations of the same thing?
4.  **Action:** Based on your analysis, should you perform an additional web search for more or better recipes?

**Decision:**
Based on your analysis, respond with ONLY a JSON object with two keys:
- "should_search": boolean (true if a web search is recommended, false otherwise)
- "reasoning": string (a brief explanation for your decision)

**Example 1:**
User Request: "easy vegetarian lasagna"
Initial Results:
- 1. Classic Beef Lasagna
- 2. Spinach and Ricotta Stuffed Shells

Your JSON Response:
{{
  "should_search": true,
  "reasoning": "The initial results are not a good match. One is not vegetarian, and the other is not lasagna. A web search is necessary to find a relevant recipe."
}}

**Example 2:**
User Request: "spicy chicken curry"
Initial Results:
- 1. Spicy Thai Green Chicken Curry
- 2. Quick and Easy Chicken Vindaloo
- 3. Creamy Butter Chicken

Your JSON Response:
{{
  "should_search": false,
  "reasoning": "The database returned three distinct and highly relevant spicy chicken curry recipes. These results are sufficient to answer the user's request."
}}

Now, analyze the provided request and results.

**User's Request:**
"{query}"

**Initial Database Results (summaries):**
---
{results}
---

**Your JSON Response:**
"""
)
