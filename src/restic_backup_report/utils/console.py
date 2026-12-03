from datetime import date, time, datetime, timedelta
from enum import Enum, StrEnum, auto
from typing import Any, Sequence
from zoneinfo import ZoneInfo

import questionary

from rich import print
from rich.console import Console
from rich.markup import escape

from tzlocal import get_localzone_name

from dateutil.rrule import rrule, SECONDLY, MINUTELY, HOURLY, DAILY, WEEKLY, MONTHLY, YEARLY

from restic_backup_report.types import is_day, is_directory, is_hour, is_integer, is_integer_between, is_minute, is_month, is_second, is_timezone, is_unsigned_int, is_year
from restic_backup_report.utils.filesystem import is_writable

console = Console()
error_console = Console(stderr=True)

class InputType(Enum):
    TEXT = auto()
    PASSWORD = auto()
    INTEGER = auto()
    BOOLEAN = auto()
    SELECT = auto()
    FILE = auto()
    DIRECTORY = auto()
    RRULE = auto()
    TIME = auto()
    DATE = auto()
    TIMEZONE = auto()


class RRuleFreqInput(StrEnum):
    SECONDLY = "Secondly"
    MINUTELY = "Minutely"
    HOURLY = "Hourly"
    DAILY = "Daily"
    WEEKLY = "Weekly"
    MONTHLY = "Monthly"
    YEARLY = "Yearly"


def print_error(error: str) -> None:
    error_console.print(
        f"[light_slate_blue]([/light_slate_blue]"
        f"[bold red]Error[/bold red]"
        f"[light_slate_blue])[/light_slate_blue] "
        f"{escape(error)}"
    )


def print_warn(warn: str):
    console.print(
        f"[light_slate_blue]([/light_slate_blue]"
        f"[bold yellow]Warning[/bold yellow]"
        f"[light_slate_blue])[/light_slate_blue] "
        f"{escape(warn)}"
    )

def request_attribute(name: str, input_type: InputType, range: tuple[int, int] | None = None,
    values: Sequence[str] | None = None, timezone: ZoneInfo | None = None) -> Any:

    match input_type:
        case InputType.TEXT:
            return questionary.text(f"{name}:").unsafe_ask()

        case InputType.PASSWORD:
            return questionary.password(f"{name}:").unsafe_ask()

        case InputType.INTEGER:

            if range is None:
                return questionary.text(f"{name}:", validate=is_integer).unsafe_ask()
            else:
                return questionary.text(f"{name}:", 
                    validate=lambda value: is_integer_between(value, range[0], range[1])
                ).unsafe_ask()

        case InputType.BOOLEAN:
            return questionary.confirm(f"{name}:").unsafe_ask()

        case InputType.SELECT:
            if values is None:
                raise ValueError(
                    f"Input '{name}' requires values"
                )

            return questionary.select(
                f"{name}:",
                choices=values,
            ).unsafe_ask()

        case InputType.FILE:
            return questionary.path(f"{name}:", validate=is_writable).unsafe_ask()

        case InputType.DIRECTORY:
            return questionary.path(f"{name}:", only_directories=True).unsafe_ask()

        case InputType.RRULE:

            if timezone is None:
                raise ValueError("For 'RRule' is the timezone required.")

            print(f"Please configure the recurrence rule for '{name}':")

            confirmed = False
            while not confirmed:

                start_date: date = request_attribute(
                    "Select the start date",
                    InputType.DATE
                )

                start_time: time = request_attribute(
                    "Select the start time",
                    InputType.TIME,
                    timezone=timezone
                )

                dtstart = datetime.combine(start_date, start_time, tzinfo=timezone)

                if dtstart > datetime.now(tz=timezone):
                    print_warn("The next reports may be empty.")

                frequence = questionary.select(
                    "Please select the frequence of the repeating task:",
                    [el.value for el in RRuleFreqInput]
                ).unsafe_ask()

                match frequence:
                    case RRuleFreqInput.SECONDLY:
                        frequence = SECONDLY
                    case RRuleFreqInput.MINUTELY:
                        frequence = MINUTELY
                    case RRuleFreqInput.HOURLY:
                        frequence = HOURLY
                    case RRuleFreqInput.DAILY:
                        frequence = DAILY
                    case RRuleFreqInput.WEEKLY:
                        frequence = WEEKLY
                    case RRuleFreqInput.MONTHLY:
                        frequence = MONTHLY
                    case RRuleFreqInput.YEARLY:
                        frequence = YEARLY

                if questionary.confirm(f"Do you want to specify an interval other than 1?").ask():
                    interval = int(questionary.text(
                        "Enter the recurrence interval:", validate=is_unsigned_int
                    ).unsafe_ask())
                else:
                   interval=1 

                # todo: Implement BYxxx

                recurrent = rrule(
                    dtstart=dtstart,
                    freq=frequence, 
                    interval=interval
                )

                print(f"The recurrent rule: '{''.join(str(recurrent).splitlines())}'")

                confirmed = questionary.confirm(
                    "Do you want to confirm these values?"
                ).unsafe_ask()

            return recurrent


        case InputType.TIME:

            if timezone is None:
                raise ValueError("For 'Time' is the timezone required.")

            print(f"{name}\nPlease enter a time in the '{timezone.key}' timezone (not UTC unless specified).")

            confirmed = False
            while not confirmed:
             
                hour = int(questionary.text(
                    "Enter the hour (0-23):",
                    validate=is_hour
                ).unsafe_ask())

                minute = int(questionary.text(
                      "Enter the minute (0-59):",
                      validate=is_minute          
                ).unsafe_ask())

                second = int(questionary.text(
                    "Enter the second (0-59):",
                    validate=is_second         
                ).unsafe_ask())

                dtime = time(
                    hour=hour,
                    minute=minute,
                    second=second
                )

                print(f"Selected time: {dtime}")

                confirmed = questionary.confirm(
                    "Do you want to confirm these values?"
                ).unsafe_ask()

            return dtime

        case InputType.DATE:

            print(f"{name}\nPlease enter a date.")

            confirmed = False
            while not confirmed:
             
                day = int(questionary.text(
                    "Enter the day (1-31):",
                    validate=is_day
                ).unsafe_ask())

                month = int(questionary.text(
                    "Enter the month (1-12):",
                    validate=is_month
                ).unsafe_ask())

                year = int(questionary.text(
                    "Enter the year (e.g. 2026):",
                    validate=is_year
                ).unsafe_ask())

                try:
                    ddate = datetime(
                        year=year,
                        month=month,
                        day=day
                    )
                except ValueError:
                    print_error("Invalid date. Please enter a valid calendar date.")
                    continue

                print(f"Selected date: {ddate}")

                confirmed = questionary.confirm(
                    "Do you want to confirm these values?"
                ).unsafe_ask()

            return ddate.date()

        case InputType.TIMEZONE:
            return questionary.text(
                f"Choose a valid timezone for {name}\n"
                f"See the full list: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones\n"
                f"e.g. your system is currently using: {get_localzone_name()}\n"
                f"> ",
                validate=is_timezone).unsafe_ask()

        case _:
            raise ValueError(f"Unsupported input type: {input_type}")