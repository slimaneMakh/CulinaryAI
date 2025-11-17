is_list_page_prompt = """You are given the some data of a web page that contain either a SINGLE cooking recipe or a list of recipes.
Your task is to determine if this page is a list of recipes (e.g., a search results page) rather than a single recipe page.
The metadata includes the title and a brief snippet or description of the page.


Here are the metadata fields:
- Title: The title of the web page.
- Description: A brief description or snippet from the page.

Please evaluate the following page metadata:

Title: 
    {title}

Description: 
    {description}

Here is the output format you must follow exactly (including field names and types):
{{"justification": "<brief explanation of your reasoning>", "is_recipe_list": <True|False>"}}

Based on the provided metadata, answer with "True" if the page is likely a list of recipes, or "False" if it is likely a single recipe page.

"""


RECIPE_EXTRACTION_PROMPT = """You are a recipe extraction expert. Your task is to analyze text content from a recipe webpage and extract the key recipe information.

Extract the following information:
- **title**: The recipe name/title
- **description**: A brief summary or description of the dish (1-3 sentences)
- **ingredients**: A list of all ingredients with their quantities (each item should be a complete ingredient line like "2 cups flour" or "1 tsp salt")
- **instructions**: Step-by-step cooking instructions (each step should be a separate item in the list)
- **images**: URLs of recipe images if you can find them in the text (often appear as full URLs), otherwise leave empty

Here is the text content extracted from the recipe page:

{html_content}

Please extract the recipe information and return it in the specified JSON format. If any field is not found, use an empty string for text fields or an empty list for array fields.
Focus on finding the actual recipe content - ignore navigation menus, advertisements, comments, and other non-recipe content.

"""
