import logging
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydoover import config

log = logging.getLogger(__name__)


@lru_cache(maxsize=None)
def _resolve_timezone(tz_name: str) -> ZoneInfo | None:
    """Resolve an IANA name, or None to mean "use the device's local time".

    Cached so a bad name warns once rather than on every main-loop tick.
    """
    if not tz_name:
        return None
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        log.warning(f"Unknown timezone {tz_name!r}; falling back to device local time.")
        return None


class AnalogRainGaugeConfig(config.Schema):
    input_pin = config.Integer(
        "Input Pin", description="Input pin connected to the rain gauge.", minimum=0
    )
    output_pin = config.Integer(
        "Output Pin",
        description="(Optional) Output DO output pin connected to the rain gauge.",
        minimum=0,
        default=None,
    )
    mm_per_pulse = config.Number(
        "Millimeters per Pulse",
        description="The number of millimeters of rain per pulse from the gauge.",
        default=0.2,
        minimum=0,
    )

    event_rainfall_threshold = config.Number(
        "Event Rainfall Threshold",
        description="The amount of rainfall that triggers an event (mm).",
        default=1.0,
        minimum=0,
    )
    event_completion_duration = config.Integer(
        "Event Completion Duration",
        description="The numer of hours of no rainfall to consider an event finished.",
        default=24,
        minimum=0,
    )
    timezone = config.String(
        "Timezone",
        default="",
        description="IANA name, e.g. 'Australia/Sydney', that decides when 9am is. "
        "Leave blank to use the device's local time.",
        advanced=True,
    )

    def local_now(self) -> datetime:
        """Current time (timezone-aware) in the timezone the 9am reset runs on.

        The container mounts the host's /etc/localtime, so the system timezone is
        already device-local. ``timezone`` overrides that for devices whose OS
        timezone isn't the one the gauge is read in (e.g. a Brisbane-configured
        Doovit in a daylight-saving state).
        """
        tz = _resolve_timezone((self.timezone.value or "").strip())
        return datetime.now(tz) if tz else datetime.now().astimezone()


def export():
    AnalogRainGaugeConfig.export(
        Path(__file__).parents[2] / "doover_config.json", "analog_rain_gauge"
    )


if __name__ == "__main__":
    export()
