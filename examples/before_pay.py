"""Verdict before pay inside CrewAI. Needs TRIBUNL_API_KEY and a model.

The draft task is guarded by a Tribunl verdict. Reject sends judge
reasoning back and the crew retries once. The payment task only runs
after a complete verdict. Your rail executes the release.
"""

import os

from crewai import Agent, Crew, Task

from crewai_tribunl import TribunlPrecedentTool, tribunl_guardrail

writer = Agent(
    role="Writer",
    goal="Write a brief where every claim is cited",
    backstory="Careful researcher",
    tools=[TribunlPrecedentTool(api_key=os.environ["TRIBUNL_API_KEY"])],
)

guardrail = tribunl_guardrail(
    api_key=os.environ["TRIBUNL_API_KEY"],
    checklist="core",
    job_value_usd=100,
    max_verdicts_per_run=3,
)

draft = Task(
    description=(
        "Check Precedent for claims-cited rejects, then write the "
        "brief with cited claims."
    ),
    expected_output="Cited brief",
    agent=writer,
    guardrail=guardrail,
    guardrail_max_retries=1,
)

pay = Task(
    description="Release payment for the approved brief.",
    expected_output="Payment released",
    agent=writer,
    context=[draft],
)

result = Crew(agents=[writer], tasks=[draft, pay]).kickoff()
print(result)
print("verdict receipt:", guardrail.last_receipt)
