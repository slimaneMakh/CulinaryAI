"""
Examples package for Culinary AI.

Each demo script includes path setup code at the top that automatically
adds the project root to sys.path, allowing the demos to be run directly
without installation:

    python examples/simple_demo.py
    python examples/semantic_search_demo.py
    python examples/rag_demo.py
    etc.

The path setup code looks like this:

    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))

This allows importing culinary_ai modules even when the package
isn't installed in the virtual environment.
"""

# import sys
# from pathlib import Path

# # Add project root to Python path (for compatibility)
# project_root = Path(__file__).parent.parent
# if str(project_root) not in sys.path:
#     sys.path.insert(0, str(project_root))
