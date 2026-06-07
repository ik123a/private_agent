from fastapi import APIRouter, Request

discord_router = APIRouter()

@discord_router.post("/webhook/discord")
async def discord_webhook(request: Request):
    """
    OpenClaw-style endpoint to receive messages from Discord.
    In a full implementation, this processes Discord interaction webhooks
    or bot mentions and forwards them to the AgentOrchestrator.
    """
    data = await request.json()
    
    return {"status": "Message received by Discord Gateway"}
