#!/usr/bin/env python3
"""Runs openadsim campaigns: `utils/campaign-runner/campaign.py run <campaign file>` (see README.md)."""

import sys

from campaign_runner.cli import main

if __name__ == "__main__":
    sys.exit(main())
