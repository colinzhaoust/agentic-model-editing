"""Public extension API. Import as `import agentic_model_editing as ame`.

Decorators register plain functions; data classes carry JSON-friendly values.
`run` executes an experiment; checkers live in `agentic_model_editing.checks`.


Next read reference.py for the public interface.
"""
from .params import Param
from .subject import Subject, Edit, Ref, Reply, PassMeter, BudgetExceeded
from .problem_types import Problem, Split, Item, Elicitor, Baseline
from .policy import Policy, Route
from .stats import Arm, Verdict, validate_result
from .runner import run
from .registry import tool, problem, referee, controller, grader, transform, backend

from ._version import __version__
from .session import Session, SessionClosed
from .stats import compare_arms, paired_interval
__all__ = ['backend', 'grader', 'transform', 'Session', 'SessionClosed', 'compare_arms', 'paired_interval', 'tool', 'problem', 'referee', 'controller', 'Param', 'Subject', 'Edit', 'Ref', 'Reply',
           'PassMeter', 'BudgetExceeded', 'Problem', 'Split', 'Item', 'Elicitor', 'Baseline', 'Policy', 'Route',
           'Arm', 'Verdict', 'validate_result', 'run']


# Legacy import paths are modules, and remain callable for decorator syntax.
# The actual implementations live in problem_types and stats.
import sys as _sys
from types import ModuleType as _ModuleType
from . import stats as _stats, problem_types as _problem_types


class _DecoratorModule(_ModuleType):
    def __call__(self, *args, **kwargs):
        return self._decorator(*args, **kwargs)


for _name, _source in [('referee', _stats), ('problem', _problem_types)]:
    _module = _DecoratorModule(__name__ + '.' + _name, _source.__doc__)
    _module.__dict__.update({k: v for k, v in vars(_source).items() if not k.startswith('_')})
    _module._decorator = globals()[_name]
    _sys.modules[_module.__name__] = _module
    globals()[_name] = _module


def _load_builtins():
    """Wire bundled components at the package boundary, outside the core."""
    import importlib
    for name in ('tools', 'problems', 'referees', 'controllers', 'graders', 'backends'):
        importlib.import_module('.' + name, __name__)


from . import registry as _registry
_registry._BUILTIN_LOADER = _load_builtins
