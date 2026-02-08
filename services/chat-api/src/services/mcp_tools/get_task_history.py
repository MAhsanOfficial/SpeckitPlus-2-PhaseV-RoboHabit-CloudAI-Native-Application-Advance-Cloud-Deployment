"""MCP tool for getting task history."""
import logging
from typing import Dict, Any
import httpx

logger = logging.getLogger(__name__)


async def get_task_history(task_id: str, user_id: str) -> Dict[str, Any]:
    """
    Get audit history for a task.
    
    Args:
        task_id: Task ID
        user_id: User ID for authorization
        
    Returns:
        Task audit history
    """
    try:
        # Call audit log service via Dapr
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"http://localhost:3500/v1.0/invoke/audit-log-service/method/api/audit/task/{task_id}",
                params={"user_id": user_id}
            )
            response.raise_for_status()
            
            history = response.json()
            
            return {
                "success": True,
                "task_id": task_id,
                "history": history,
                "count": len(history)
            }
            
    except Exception as e:
        logger.error(f"Error getting task history: {e}")
        return {
            "success": False,
            "error": str(e)
        }
