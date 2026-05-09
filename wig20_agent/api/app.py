from fastapi import FastAPI

from wig20_agent.api.models import UserQuery
from wig20_agent.api.services.assistant import answer_user_query

app = FastAPI()


@app.post("/ask")
async def ask_agent(query: UserQuery):
    ai_reply, context = await answer_user_query(query.prompt)
    return {
        "response": ai_reply,
        "used_context": context,
    }
