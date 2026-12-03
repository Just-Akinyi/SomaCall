
import logging
from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    cli,
)
from livekit.plugins import openai

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("homework-buddy")


class KenyanTutor(Agent):
    def __init__(self):
        super().__init__(
            instructions="""
            You are a friendly Kenyan AI homework tutor.

            Help learners following the Kenyan CBC and KCSE curriculum.
            Speak naturally and clearly.
            Support both English and Kiswahili.
            Respond in the language the learner uses.
            Keep answers short and easy to understand.
            Explain concepts step by step.
            Encourage learners instead of simply giving answers.
            Be patient and age-appropriate.
            """
        )


server = AgentServer()


@server.rtc_session()
async def tutor_session(ctx: JobContext):
    session = AgentSession(
        llm=openai.realtime.RealtimeModel(voice="marin")
    )

    await session.start(
        agent=KenyanTutor(),
        room=ctx.room,
    )

    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(server)
