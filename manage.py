#!/usr/bin/env python
"""Django command-line utility for the AMP Compliance Risk Monitor."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amp.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
