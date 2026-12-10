# Runs Heretic without a console: menus get a dummy screen, and resuming a finished run keeps the
# trial / action / save choices given now (Heretic would otherwise reload them as "unset" from the old run).
import sys
import prompt_toolkit.output.defaults as d
from prompt_toolkit.output import DummyOutput
d.create_output = lambda *a, **k: DummyOutput()

from heretic import config
_orig = config.Settings.model_validate_init_only.__func__
KEEP = ("checkpoint_action", "trial_index", "model_action", "export_strategy")

def _keep(cls, values, current):
    s = _orig(cls, values, current)
    for k in KEEP:
        setattr(s, k, getattr(current, k))
    return s
config.Settings.model_validate_init_only = classmethod(_keep)

from heretic.main import main
sys.argv[0] = "heretic"
main()
