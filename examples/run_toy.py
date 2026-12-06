"""Run from the repository after pip install -e ."""
import agentic_model_editing as ame

result = ame.run(problem='toy.habit', controller='grid.route', budget=25)
from agentic_model_editing.display import human
print(human(result['verdict']['means']))
