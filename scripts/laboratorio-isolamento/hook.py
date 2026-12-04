#!/usr/bin/env python3
import json
import os
import sys
import time

with open(os.environ.get("HOOK_LOG", sys.argv[2]), "a") as f:
    f.write(json.dumps({"t": time.time(), "origem": sys.argv[1], "pid": os.getpid()}) + "\n")
