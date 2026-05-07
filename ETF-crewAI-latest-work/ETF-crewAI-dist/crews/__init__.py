"""
Crews package.

A *crew* bundles together a set of agents and tasks.  Each crew module
exposes a ``create_*_crew()`` function that returns a fully configured
``Crew`` instance ready to be kicked off.
"""

from crews.base_crew import BaseCrewFactory  # noqa: F401
