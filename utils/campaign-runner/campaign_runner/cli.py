"""Command line: campaign.py run <campaign file> [--only RUN_ID ...] [--dry-run]"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

from .campaign_file import CampaignError, load
from .overlays import OverlayError
from .runner import RunError, run_campaign

LOGGER = logging.getLogger("campaign")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="campaign.py", description="Runs openadsim campaigns.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run every run of a campaign that is not accepted yet")
    run.add_argument("campaign_file", type=Path)
    run.add_argument("--only", nargs="+", default=[], metavar="RUN_ID", help="run only these runs")
    run.add_argument("--dry-run", action="store_true", help="list the runs and their overlays, start nothing")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    try:
        campaign = load(args.campaign_file)
        return run_campaign(campaign, args.campaign_file, args.only, args.dry_run)
    except (CampaignError, OverlayError, RunError) as error:
        LOGGER.error("%s", error)
        return 2
    except subprocess.CalledProcessError as error:
        LOGGER.error("%s failed with exit code %d", " ".join(error.cmd), error.returncode)
        return 2
    except KeyboardInterrupt:
        LOGGER.warning("Interrupted; the next start continues with the runs not accepted yet")
        return 130
