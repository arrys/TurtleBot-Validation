"""Convert the TurtleBot RoboChart model and its imports to AADL."""

import argparse
from pathlib import Path

from robotransform.output import write_generated_files
from robotransform.robochart.convert import generate_aadl_bundle
from textx.exceptions import TextXError


DEFAULT_MODEL = Path("navigation-case-study/Concept/RoboChart/Turtlebot.rct")
DEFAULT_OUTPUT = Path("output/aadl")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help=f"Root model (default: {DEFAULT_MODEL}).")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Output directory (default: {DEFAULT_OUTPUT}).")
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"Model file not found: {args.model}. Run bash pull-models.sh or pass --model.")

    try:
        bundle = generate_aadl_bundle(args.model)
        write_generated_files(args.output, bundle)
    except (OSError, ValueError, TypeError, TextXError) as error:
        parser.error(str(error))

    print(f"Wrote {len(bundle)} files to {args.output}.")
