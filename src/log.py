import logging, sys
from . import config

_done = False

def setup_logging():
    """Həm fayla (logs/pipeline.log), həm ekrana yazır. Təkrar çağırışa davamlıdır."""
    global _done
    if _done:
        return
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    root = logging.getLogger("pipeline")
    root.setLevel(logging.INFO)
    root.propagate = False
    fh = logging.FileHandler(config.LOG_FILE, encoding="utf-8"); fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout); sh.setFormatter(fmt)
    root.addHandler(fh); root.addHandler(sh)
    _done = True
