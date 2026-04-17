#!/usr/bin/env python3

import click

from .main import generate
from .main import list as list_emails


@click.group()
def cli():
    pass


@click.command()
@click.option(
    "--count", default=5, help="How many emails to generate", type=int
)
def generatecommand(count: int):
    "Generate emails"
    try:
        generate_result = generate(count)
        if hasattr(generate_result, "__await__"):
            import asyncio

            asyncio.run(generate_result)
    except KeyboardInterrupt:
        pass


@click.command()
@click.option(
    "--active/--inactive", default=True, help="Filter Active / Inactive emails"
)
@click.option("--search", default=None, help="Search emails")
def listcommand(active, search):
    "List emails"
    try:
        list_result = list_emails(active, search)
        if hasattr(list_result, "__await__"):
            import asyncio

            asyncio.run(list_result)
    except KeyboardInterrupt:
        pass


cli.add_command(listcommand, name="list")
cli.add_command(generatecommand, name="generate")

if __name__ == "__main__":
    cli()
