"""mishmar — the orchestration layer over the DevSecOps suite.

It runs every tool (shomer, galah, …), merges their findings into one shape,
applies one policy, and emits one report. The base tools are in Go; this layer,
the one that commands them and speaks for all of them, is pure Python.
"""
__version__ = "0.1.0"
