"""Configurable countdown thresholds for Metra Tracker devices."""

from __future__ import annotations

import logging
import math

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import COUNTDOWN_THRESHOLDS_SIGNAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

THRESHOLDS = (
    ("green_until", "1. Countdown green starts (minutes before departure)", 23),
    ("yellow_until", "2. Countdown yellow starts (minutes before departure)", 18),
    ("red_until", "3. Countdown red starts (minutes before departure)", 15),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up per-route countdown settings."""
    registry = er.async_get(hass)
    for key in ("green_minimum", "green_maximum", "yellow_minutes"):
        entity_id = registry.async_get_entity_id("number", DOMAIN, f"metra_{entry.entry_id}_{key}")
        if entity_id is not None:
            registry.async_remove(entity_id)
    async_add_entities(
        [MetraThresholdNumber(entry, key, name, default) for key, name, default in THRESHOLDS]
    )


class MetraThresholdNumber(RestoreNumber):
    """A persistent countdown threshold associated with a Metra device."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 1440
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, entry: ConfigEntry, key: str, name: str, default: int) -> None:
        """Initialize a threshold."""
        self._attr_unique_id = f"metra_{entry.entry_id}_{key}"
        self._entry_id = entry.entry_id
        self._key = key
        self._attr_name = name
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})
        self._attr_native_value = default

    @staticmethod
    def _valid(value: float) -> bool:
        return math.isfinite(value) and 0 <= value <= 1440 and value % 1 == 0

    async def async_added_to_hass(self) -> None:
        """Restore the configured threshold."""
        await super().async_added_to_hass()
        data = await self.async_get_last_number_data()
        if data is not None and data.native_value is not None:
            if self._valid(data.native_value):
                self._attr_native_value = data.native_value
            else:
                _LOGGER.warning("Invalid restored value for %s; using default", self.name)
        self._publish_value()
        self.async_on_remove(self._remove_value)

    async def async_set_native_value(self, value: float) -> None:
        """Update the threshold."""
        if not self._valid(value):
            raise HomeAssistantError("Threshold must be a whole number from 0 to 1440 minutes")
        self._attr_native_value = value
        self._publish_value()
        self.async_write_ha_state()

    def _publish_value(self) -> None:
        thresholds = self.hass.data[DOMAIN].setdefault(self._entry_id, {}).setdefault(
            "countdown_thresholds", {}
        )
        thresholds[self._key] = self._attr_native_value
        async_dispatcher_send(self.hass, COUNTDOWN_THRESHOLDS_SIGNAL.format(self._entry_id))

    def _remove_value(self) -> None:
        thresholds = self.hass.data[DOMAIN][self._entry_id]["countdown_thresholds"]
        thresholds.pop(self._key, None)
        async_dispatcher_send(self.hass, COUNTDOWN_THRESHOLDS_SIGNAL.format(self._entry_id))
