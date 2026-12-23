"""sensor Entities."""
import logging
import time, datetime
import math
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers import entity_registry as er
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    COORDINATOR,
    DOMAIN,
    CONF_WEB_HOST,
    CONF_SENSORS,
    KEY_ADDRESS,
    KEY_LASTSTOPTIME,
    KEY_LASTRUNTIME,
    KEY_LASTONLINETIME,
    KEY_LASTOFFLINETIME,
    KEY_LASTSEEN,
    KEY_PARKING_TIME,
    KEY_SPEED,
    KEY_TOTALKM,
    KEY_STATUS,
    KEY_ACC,
    KEY_BATTERY,
    KEY_BATTERY_STATUS,
    KEY_RUNORSTOP,
    KEY_SHAKE,
    KEY_TODAY_DIS,
    KEY_YESTERDAY_DIS,
    KEY_MONTH_DIS,
    KEY_YEAR_DIS,
    KEY_CHARGE_DURATION,
    KEY_CHARGE_DISTANCE,
)

_LOGGER = logging.getLogger(__name__)

SENSOR_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key=KEY_ADDRESS,
        name="address",
        icon="mdi:map"
    ),
    SensorEntityDescription(
        key=KEY_PARKING_TIME,
        name="parkingtime",
        icon="mdi:parking"
    ),
    SensorEntityDescription(
        key=KEY_LASTSTOPTIME,
        name="laststoptime",
        icon="mdi:timer-stop"
    ),
    SensorEntityDescription(
        key=KEY_LASTRUNTIME,
        name="lastruntime",
        icon="mdi:timer-star"
    ),
    SensorEntityDescription(
        key=KEY_LASTOFFLINETIME,
        name="lastofflinetime",
        icon="mdi:timer-stop"
    ),
    SensorEntityDescription(
        key=KEY_LASTONLINETIME,
        name="lastonlinetime",
        icon="mdi:timer-star"
    ),
    SensorEntityDescription(
        key=KEY_SPEED,
        name="speed",
        unit_of_measurement = "km/h",
        device_class = "speed",
        state_class = SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=KEY_TOTALKM,
        name="totalkm",
        unit_of_measurement = "km",
        device_class = "distance",
        state_class = SensorStateClass.TOTAL_INCREASING,
    ),
    SensorEntityDescription(
        key=KEY_STATUS,
        name="status",
        icon="mdi:car-brake-alert"
    ),
    SensorEntityDescription(
        key=KEY_ACC,
        name="acc",
        icon="mdi:engine"
    ),
    SensorEntityDescription(
        key=KEY_RUNORSTOP,
        name="runorstop",
        icon="mdi:run"
    ),
    SensorEntityDescription(
        key=KEY_SHAKE,
        name="shake",
        icon="mdi:vibrate"
    ),
    SensorEntityDescription(
        key=KEY_BATTERY,
        name="powbattery",
        unit_of_measurement = "V",
        device_class = "voltage",
        state_class = SensorStateClass.MEASUREMENT,
        icon="mdi:car-battery"
    ),
    SensorEntityDescription(
        key=KEY_BATTERY_STATUS,
        name="battery_status",
        icon="mdi:battery"
    ),
    SensorEntityDescription(
        key=KEY_LASTSEEN,
        name="lastseen",
        icon="mdi:eye-check"
    ),
    SensorEntityDescription(
        key=KEY_TODAY_DIS,
        name="today_dis",
        unit_of_measurement="km",
        device_class="distance",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
    ),
    SensorEntityDescription(
        key=KEY_YESTERDAY_DIS,
        name="yesterday_dis",
        unit_of_measurement="km",
        device_class="distance",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
    ),
    SensorEntityDescription(
        key=KEY_MONTH_DIS,
        name="month_dis",
        unit_of_measurement="km",
        device_class="distance",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
    ),
    SensorEntityDescription(
        key=KEY_YEAR_DIS,
        name="year_dis",
        unit_of_measurement="km",
        device_class="distance",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
    ),
    SensorEntityDescription(
        key=KEY_CHARGE_DURATION,
        name="charge_duration",
        icon="mdi:battery-clock",
    ),
    SensorEntityDescription(
        key=KEY_CHARGE_DISTANCE,
        name="charge_distance",
        unit_of_measurement="km",
        device_class="distance",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery-arrow-up-outline",
    ),
)

SENSOR_TYPES_MAP = { description.key: description for description in SENSOR_TYPES }
#_LOGGER.debug("SENSOR_TYPES_MAP: %s" ,SENSOR_TYPES_MAP)

SENSOR_TYPES_KEYS = { description.key for description in SENSOR_TYPES }
#_LOGGER.debug("SENSOR_TYPES_KEYS: %s" ,SENSOR_TYPES_KEYS)

async def async_setup_entry(hass, config_entry, async_add_entities):
    """Add tuqiang entities from a config_entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id][COORDINATOR]
    webhost = config_entry.data[CONF_WEB_HOST]
    enabled_sensors = [s for s in config_entry.options.get(CONF_SENSORS, []) if s in SENSOR_TYPES_KEYS]
    entity_registry = er.async_get(hass) if webhost == "tuqiang123.com" else None
    
    _LOGGER.debug("coordinator sensors: %s", coordinator.data)
    _LOGGER.debug("enabled_sensors: %s" ,enabled_sensors)
    
    for coordinatordata in coordinator.data:
        _LOGGER.debug("coordinatordata")
        _LOGGER.debug(coordinatordata)
    
        sensors = []
        charge_tracking_enabled = (
            webhost == "tuqiang123.com"
            and coordinator.charge_tracking_enabled(coordinatordata)
        )
        device_sensors = [
            sensor_type for sensor_type in enabled_sensors
            if sensor_type not in (KEY_CHARGE_DURATION, KEY_CHARGE_DISTANCE)
            or charge_tracking_enabled
        ]
        if charge_tracking_enabled:
            for charge_sensor in (KEY_CHARGE_DURATION, KEY_CHARGE_DISTANCE):
                if charge_sensor not in device_sensors:
                    device_sensors.append(charge_sensor)
        elif entity_registry is not None:
            location_key = coordinator.data[coordinatordata].get("location_key")
            if location_key:
                for charge_sensor in (KEY_CHARGE_DURATION, KEY_CHARGE_DISTANCE):
                    entity_id = entity_registry.async_get_entity_id(
                        "sensor", DOMAIN, f"{location_key}-{charge_sensor}"
                    )
                    if entity_id:
                        entity_registry.async_remove(entity_id)
        for sensor_type in device_sensors:
            _LOGGER.debug("sensor_type: %s" ,sensor_type)
            sensors.append(CloudGPSSensorEntity(webhost, coordinatordata, SENSOR_TYPES_MAP[sensor_type], coordinator))
            
        async_add_entities(sensors, False)

class CloudGPSSensorEntity(CoordinatorEntity):
    """Define an sensor entity with state restoration."""
    
    _attr_has_entity_name = True
      
    def __init__(self, webhost, imei, description, coordinator):
        """Initialize."""
        super().__init__(coordinator)
        self.entity_description = description
        self._webhost = webhost
        self._imei = imei        
        self.coordinator = coordinator
        self._unique_id = f"{self.coordinator.data[self._imei]['location_key']}-{description.key}"

        self._attr_translation_key = f"{self.entity_description.name}"
        self._state = None
        self._attrs = {}
        
        # 立即尝试加载状态
        self._load_state()

        _LOGGER.debug(self._state)

    @property
    def unique_id(self):
        return self._unique_id
        
    @property
    def device_info(self):
        """Return the device info."""
        return {
            "identifiers": {(DOMAIN, self.coordinator.data[self._imei]["location_key"])},
            "name": self._imei,
            "manufacturer": self._webhost,
            "entry_type": DeviceEntryType.SERVICE,
            "model": self.coordinator.data[self._imei]["deviceinfo"]["device_model"],
            "sw_version": self.coordinator.data[self._imei]["deviceinfo"]["sw_version"],
        }

    @property
    def should_poll(self):
        """Return the polling requirement of the entity."""
        return True

    @property
    def native_value(self):
        """Return battery value of the device."""
        return self._state

    @property
    def state(self):
        """Return the state."""
        return self._state
    
    @property
    def unit_of_measurement(self):
        """Return the unit_of_measurement."""
        if self.entity_description.unit_of_measurement:
            return self.entity_description.unit_of_measurement
        
    @property
    def device_class(self):
        """Return the unit_of_measurement."""
        if self.entity_description.device_class:
            return self.entity_description.device_class

    @property
    def state_class(self):
        """Return the state class used for long-term statistics."""
        if self.entity_description.state_class:
            return self.entity_description.state_class

    @property
    def state_attributes(self): 
        return self._attrs
        
    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._load_state()
        self.async_write_ha_state()
    
    async def async_added_to_hass(self):
        """Call when entity about to be added to hass."""
        self.async_on_remove(
            self.coordinator.async_add_listener(self._handle_coordinator_update)
        )
        
        if self.coordinator.data.get(self._imei):
            self._load_state()
            self.async_write_ha_state()


    async def async_update(self):
        """Update sensor entity."""
        _LOGGER.debug("%s Refreshing sensor data: %s", self._imei, self.entity_description.key)
        #await self.coordinator.async_request_refresh()
        self._load_state()
        self.async_write_ha_state()

    @staticmethod
    def _numeric_state(value):
        """Return a finite numeric sensor state, or None for invalid source data."""
        if isinstance(value, bool):
            return None
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None

    def _load_state(self):
        """Load state from the coordinator data."""
        if self.coordinator.data.get(self._imei):
            # Set initial state based on the entity description key
            attrs = self.coordinator.data[self._imei].get("attrs")
            if not isinstance(attrs, dict):
                self._state = None
                self._attrs = {"querytime": None}
                return
            if self.entity_description.key == "parkingtime":
                self._state = attrs.get("parkingtime")
            elif self.entity_description.key == "laststoptime":
                self._state = attrs.get("laststoptime")
            elif self.entity_description.key == "lastruntime":
                self._state = attrs.get("lastruntime")
            elif self.entity_description.key == "lastonlinetime":
                self._state = attrs.get("lastonlinetime")
            elif self.entity_description.key == "lastofflinetime":
                self._state = attrs.get("lastofflinetime")
            elif self.entity_description.key == "lastseen":
                self._state = attrs.get("lastseen")
            elif self.entity_description.key == "address":
                self._state = attrs.get("address")
            elif self.entity_description.key == "speed":
                self._state = self._numeric_state(attrs.get("speed"))
            elif self.entity_description.key == "totalkm":
                total_km = self._numeric_state(attrs.get("totalKm"))
                self._state = round(total_km, 2) if total_km is not None else None
            elif self.entity_description.key == "acc":
                self._state = attrs.get("acc")
            elif self.entity_description.key == "runorstop":
                self._state = attrs.get("runorstop")
            elif self.entity_description.key == "shake":
                self._state = attrs.get("shake")
            elif self.entity_description.key == "powbattery":
                self._state = self._numeric_state(attrs.get("powbatteryvoltage"))
            elif self.entity_description.key == "battery_status":
                self._state = attrs.get("battery_status")
            elif self.entity_description.key == "status":
                self._state = self.coordinator.data[self._imei].get("status")
            elif self.entity_description.key == "today_dis":
                self._state = self._numeric_state(attrs.get("today_dis"))
            elif self.entity_description.key == "yesterday_dis":
                self._state = self._numeric_state(attrs.get("yesterday_dis"))
            elif self.entity_description.key == "month_dis":
                self._state = self._numeric_state(attrs.get("month_dis"))
            elif self.entity_description.key == "year_dis":
                self._state = self._numeric_state(attrs.get("year_dis"))
            elif self.entity_description.key == "charge_duration":
                self._state = attrs.get("charge_duration")
            elif self.entity_description.key == "charge_distance":
                self._state = self._numeric_state(attrs.get("charge_distance"))
            if self.entity_description.key == KEY_CHARGE_DURATION:
                self._attrs = {}
            else:
                self._attrs = {"querytime": attrs.get("querytime")}
            
        else:
            # 保持最后的有效状态
            _LOGGER.warning("Failed to obtain new coordinates, using last known state: %s", self._state)

