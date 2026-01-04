"""
CulinaryAI Worker

This script runs a standalone worker that processes background tasks from the
file-based task queue.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

from rich.console import Console

from src.models.task import Task, TaskStatus
from src.tavily_recipe_search import TavilyRecipeSearcher

# Constants
TASK_QUEUE_PATH = Path("task_queue")
PENDING_DIR = TASK_QUEUE_PATH / "pending"
PROCESSING_DIR = TASK_QUEUE_PATH / "processing"
COMPLETED_DIR = TASK_QUEUE_PATH / "completed"
FAILED_DIR = TASK_QUEUE_PATH / "failed"
POLL_INTERVAL = 5  # seconds

console = Console()


def process_task(task_path: Path, searcher: TavilyRecipeSearcher) -> None:
    """
    Processes a single task.

    1. Moves task to processing.
    2. Executes the web search.
    3. Moves task to completed/failed.
    """
    console.log(f"Processing task: {task_path.name}")

    # Move to processing
    processing_path = PROCESSING_DIR / task_path.name
    task_path.rename(processing_path)

    try:
        # Load and update task status
        with open(processing_path, "r+") as f:
            data = json.load(f)
            task = Task(**data)
            task.status = TaskStatus.PROCESSING
            task.started_at = datetime.utcnow()
            
            f.seek(0)
            f.write(task.model_dump_json(indent=4))
            f.truncate()

        # --- Execute the core logic ---
        console.log(f"Running web search for query: '{task.query}'")
        # Note: The searcher stores recipes in the DB and returns them.
        # The worker's job is just to orchestrate this and update the task.
        new_recipes = searcher.search_and_store_sync(task.query)
        recipe_ids = [recipe["id"] for recipe in new_recipes]
        # -----------------------------

        # Update task with results
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.utcnow()
        task.result = recipe_ids
        
        with open(processing_path, "w") as f:
            f.write(task.model_dump_json(indent=4))

        # Move to completed
        completed_path = COMPLETED_DIR / processing_path.name
        processing_path.rename(completed_path)
        console.log(f"[green]Task {task.task_id} completed successfully.[/green]")

    except Exception as e:
        console.log(f"[red]Error processing task {task_path.name}: {e}[/red]")
        # Try to update the task file with the error
        try:
            with open(processing_path, "r+") as f:
                data = json.load(f)
                task = Task(**data)
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.utcnow()
                task.error = str(e)
                
                f.seek(0)
                f.write(task.model_dump_json(indent=4))
                f.truncate()
            
            failed_path = FAILED_DIR / processing_path.name
            processing_path.rename(failed_path)
        except Exception as inner_e:
            console.log(f"[bold red]Failed to even move task to failed directory: {inner_e}[/bold red]")
        
        # Re-raise the exception to be caught by the main loop if needed
        raise

def main():
    """
    Main worker loop.
    """
    console.log("[bold green]🚀 CulinaryAI Worker started.[/bold green]")
    console.log(f"Watching for tasks in: {PENDING_DIR.resolve()}")
    
    # Initialize the searcher once
    # This is important as it loads models into memory
    try:
        searcher = TavilyRecipeSearcher()
    except Exception as e:
        console.log(f"[bold red]Failed to initialize TavilyRecipeSearcher: {e}[/bold red]")
        console.log("Please check your API keys and environment setup.")
        return

    while True:
        try:
            # Find the oldest task in the pending directory
            pending_tasks = sorted(PENDING_DIR.glob("*.json"), key=os.path.getctime)

            if not pending_tasks:
                time.sleep(POLL_INTERVAL)
                continue

            task_path = pending_tasks[0]
            process_task(task_path, searcher)

        except KeyboardInterrupt:
            console.log("\n[bold yellow]🛑 Worker shutting down.[/bold yellow]")
            break
        except Exception as e:
            console.log(f"[bold red]An unexpected error occurred in the main loop: {e}[/bold red]")
            # Sleep for a bit to avoid rapid-fire failures
            time.sleep(POLL_INTERVAL * 2)


if __name__ == "__main__":
    main()
