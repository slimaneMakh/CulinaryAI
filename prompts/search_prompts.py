"""Prompts for recipe search and filtering."""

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
