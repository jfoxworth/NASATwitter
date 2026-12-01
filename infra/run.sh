#!/bin/sh
export PYTHONPATH="/var/task:/var/runtime"
exec python -m server.web
