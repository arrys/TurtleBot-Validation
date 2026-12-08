"""Run the TurtleBot model conversion stages."""

import argparse
from pathlib import Path

from robotransform.codegen.api import PythonCodegenOptions, generate_python_from_aadl
from robotransform.output import write_generated_files
from robotransform.robochart.convert import generate_aadl_bundle
from textx.exceptions import TextXError


DEFAULT_MODEL = Path("navigation-case-study/Concept/RoboChart/Turtlebot.rct")
DEFAULT_AADL = Path("output/aadl")
DEFAULT_PYTHON = Path("output/python")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert the TurtleBot RoboChart model and its imports to AADL.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help=f"Root model (default: {DEFAULT_MODEL}).")
    parser.add_argument("--output", type=Path, default=DEFAULT_AADL, help=f"Output directory (default: {DEFAULT_AADL}).")
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"Model file not found: {args.model}. Run bash pull-models.sh or pass --model.")

    try:
        bundle = generate_aadl_bundle(args.model)
        write_generated_files(args.output, bundle)
    except (OSError, ValueError, TypeError, TextXError) as error:
        parser.error(str(error))

    print(f"Wrote {len(bundle)} files to {args.output}.")


def to_python() -> None:
    parser = argparse.ArgumentParser(description="Generate TurtleBot Python code from AADL.")
    parser.add_argument("--model", type=Path, default=DEFAULT_AADL,
                        help=f"AADL bundle directory or model.aadl.json (default: {DEFAULT_AADL}).")
    parser.add_argument("--output", type=Path, default=DEFAULT_PYTHON,
                        help=f"Output directory (default: {DEFAULT_PYTHON}).")
    args = parser.parse_args()

    if not (args.model.is_dir() or args.model.is_file()):
        parser.error(f"AADL input not found: {args.model}. Run uv run --locked turtlebot-to-aadl or pass --model.")

    try:
        files = generate_python_from_aadl(
            args.model, PythonCodegenOptions(fully_generated=True, message_channels=True)
        )
        write_generated_files(args.output, files)
    except (OSError, ValueError, TypeError) as error:
        parser.error(str(error))

    print(f"Wrote {len(files)} files to {args.output}.")
