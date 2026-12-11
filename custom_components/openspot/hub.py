"""Zustand des openSPOT, gespeist aus den WebSocket-Push-Nachrichten."""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .api import OpenSpotClient, OpenSpotError, decode
from .const import (
    ET_DATA,
    ET_FROM_MODEM,
    ET_MODES,
    ET_PRIVATE,
    ET_START,
    ET_TIMEOUT,
    ET_TS2,
    HISTORY_SIZE,
)

_LOGGER = logging.getLogger(__name__)

# Nachrichten, die keine Entität betreffen (kommen sehr häufig)
QUIET_TYPES = {"status", "log", "netchk", "apclientinfo"}
# Anrufe, die älter sind, gelten als Wiedergabe beim Verbinden (kein Ereignis)
LIVE_MAX_AGE = 90


def _num(value: Any) -> float | None:
    """'26.8°C' -> 26.8"""
    if value is None or isinstance(value, (int, float)):
        return value
    import re

    m = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(m.group()) if m else None


class OpenSpotHub:
    """Hält alle Daten und benachrichtigt Entitäten."""

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        password: str,
        device: dict,
        on_auth_error: Callable[[], None] | None = None,
    ) -> None:
        self.hass = hass
        self.device = device  # Antwort von /check
        self.client = OpenSpotClient(
            async_get_clientsession(hass),
            host,
            password,
            on_message=self._on_message,
            on_connection=self._on_connection,
            on_auth_error=on_auth_error,
        )
        self._listeners: list[Callable[[str], None]] = []
        self.call_end_listeners: list[Callable[[dict], None]] = []

        self.state: int | None = None
        self.connector: int | None = None
        self.connected_to: str | None = None
        self.server: str | None = None
        self.modem_mode: int | None = None
        self.wifi_rssi: int | None = None
        self.boot_time: datetime | None = None
        self.power: dict[str, Any] = {}
        self.info: dict[str, Any] = {}
        self.fwu: dict[str, Any] = {}
        self.fwu_parts: list[dict[str, Any]] = []
        self.profiles: list[str] = []
        self.active_profile: int | None = None

        self.csd: dict[str, dict[str, Any]] = {}  # ID -> Rufzeichen-Daten
        self.active_call: dict[str, Any] | None = None
        self.last_call: dict[str, Any] | None = None
        self.history: deque[dict[str, Any]] = deque(maxlen=HISTORY_SIZE)
        self._seen_calls: deque[tuple] = deque(maxlen=200)

    # ---------- Lebenszyklus ----------

    async def async_start(self) -> None:
        self.client.start()

    async def async_stop(self) -> None:
        await self.client.stop()

    @property
    def available(self) -> bool:
        return self.client.connected

    @callback
    def async_add_listener(self, cb: Callable[[str], None]) -> CALLBACK_TYPE:
        self._listeners.append(cb)

        def remove() -> None:
            self._listeners.remove(cb)

        return remove

    @callback
    def _notify(self, kind: str) -> None:
        for cb in list(self._listeners):
            cb(kind)

    @callback
    def _on_connection(self, connected: bool) -> None:
        if connected:
            self.hass.async_create_task(self._load_initial())
        else:
            if self.active_call:
                self.active_call = None
        self._notify("connection")

    async def _load_initial(self) -> None:
        """Werte holen, die nicht automatisch gepusht werden."""
        for cgi, handler in (
            ("connector", self._handle_connector_resp),
            ("cpsettings", self._handle_cpsettings),
            ("modemmode", self._handle_modemmode_resp),
            ("info", self._handle_info),
        ):
            try:
                handler(await self.client.get(cgi))
            except (OpenSpotError, asyncio.TimeoutError) as err:
                _LOGGER.debug("openSPOT get %s failed: %s", cgi, err)
        self._notify("initial")

    # ---------- Antworten ----------

    def _handle_connector_resp(self, resp: Any) -> None:
        if isinstance(resp, dict) and "connector" in resp:
            self.connector = int(resp["connector"])

    def _handle_cpsettings(self, resp: Any) -> None:
        if isinstance(resp, dict):
            if "cp_names" in resp:
                self.profiles = [decode(n) for n in resp["cp_names"]]
            if "active_cp" in resp:
                self.active_profile = int(resp["active_cp"])

    def _handle_modemmode_resp(self, resp: Any) -> None:
        if isinstance(resp, dict) and "mode" in resp:
            self.modem_mode = int(resp["mode"])

    def _handle_info(self, resp: Any) -> None:
        if isinstance(resp, dict):
            self.info = resp

    # ---------- Steuerung ----------

    async def async_set_connector(self, connector_id: int) -> None:
        resp = await self.client.post("connector", {"connector": connector_id})
        self._handle_connector_resp(resp)
        self._notify("connector")

    async def async_set_profile(self, index: int) -> None:
        resp = await self.client.post("cpsettings", {"active_cp": index})
        self._handle_cpsettings(resp)
        self._notify("profile")

    async def async_reboot(self) -> None:
        await self.client.post("reboot", {"reset_config": 0, "reset_all_configs": 0})

    # ---------- Push-Nachrichten ----------

    @callback
    def _on_message(self, msg: dict[str, Any]) -> None:
        mtype = msg.get("type")
        if mtype in QUIET_TYPES:
            return
        handler = getattr(self, f"_msg_{mtype}", None)
        if handler is None:
            return
        if handler(msg) is not False:
            self._notify(mtype)

    def _msg_state(self, msg: dict) -> bool:
        new = int(msg.get("state", 0))
        if new == self.state:
            return False
        self.state = new
        return True

    def _msg_connector(self, msg: dict) -> None:
        self.connector = int(msg.get("id", 0))

    def _msg_connectedto(self, msg: dict) -> None:
        self.connected_to = decode(msg.get("to")) or None
        self.server = decode(msg.get("server")) or None

    def _msg_modemmode(self, msg: dict) -> None:
        self.modem_mode = int(msg.get("mode", 0))

    def _msg_wifirssi(self, msg: dict) -> bool:
        new = msg.get("dbm")
        if new == self.wifi_rssi:
            return False
        self.wifi_rssi = new
        return True

    def _msg_time(self, msg: dict) -> bool:
        up = msg.get("up")
        if up is None:
            return False
        boot = (dt_util.utcnow() - timedelta(seconds=int(up))).replace(microsecond=0)
        if self.boot_time and abs((boot - self.boot_time).total_seconds()) < 120:
            return False
        self.boot_time = boot
        return True

    def _msg_pwr(self, msg: dict) -> bool:
        keys = ("percent", "charging", "detected", "remaining_min", "cpu_temp", "mv", "curr_ma", "fault")
        new = {k: msg.get(k) for k in keys}
        new["cpu_temp"] = _num(new["cpu_temp"])
        new["mv"] = _num(new["mv"])
        new["curr_ma"] = _num(new["curr_ma"])
        if new == self.power:
            return False
        self.power = new
        return True

    def _msg_fwustate(self, msg: dict) -> bool:
        new = {
            "state": msg.get("state"),
            "progress": msg.get("progress"),
            "dlname": decode(msg.get("dlname")) or None,
            "retryinsecs": msg.get("retryinsecs"),
            "rebootat": msg.get("rebootat"),
        }
        if new == self.fwu:
            return False
        self.fwu = new
        return True

    def _msg_fwuinfo(self, msg: dict) -> bool:
        parts = msg.get("parts") or []
        if parts == self.fwu_parts:
            return False
        self.fwu_parts = parts
        return True

    def _msg_info(self, msg: dict) -> None:
        self._handle_info(msg.get("info"))

    def _msg_csd(self, msg: dict) -> bool:
        cid = str(msg.get("id", ""))
        entry = {
            k: decode(msg.get(k))
            for k in ("callsign", "name", "city", "state", "country")
            if msg.get(k)
        }
        if cid:
            self.csd[cid] = entry
            if len(self.csd) > 500:
                self.csd.pop(next(iter(self.csd)))
        call = self.active_call
        if call and (call["src_id"] == cid or call["src"] == entry.get("callsign")):
            call.update({"callsign": entry.get("callsign") or call["callsign"], **{
                k: entry.get(k) for k in ("name", "city", "state", "country") if entry.get(k)
            }})
            return True
        return False

    def _msg_ta(self, msg: dict) -> bool:
        if self.active_call and self.active_call["id"] == msg.get("id"):
            self.active_call["talker_alias"] = decode(msg.get("ta"))
            return True
        return False

    def _msg_callupdate(self, msg: dict) -> bool:
        call = self.active_call
        if not call or call["id"] != msg.get("id"):
            return False
        call["rssi"] = msg.get("rssi") or None
        call["bit_errors"] = msg.get("bit_errors")
        call["lost"] = msg.get("lost")
        return True

    def _lookup(self, src: str) -> dict[str, Any]:
        return self.csd.get(src) or next(
            (v for v in self.csd.values() if v.get("callsign") == src), {}
        )

    def _msg_calllog(self, msg: dict) -> None:
        et = int(msg.get("entrytype", 0))
        src = str(decode(msg.get("src", ""))).strip()
        dst = str(decode(msg.get("dst", ""))).strip()
        mode = next((n for bit, n in ET_MODES.items() if et & bit), None)
        if et & ET_START:
            info = self._lookup(src)
            self.active_call = {
                "id": msg.get("id"),
                "src": src,
                "src_id": src,
                "callsign": info.get("callsign") or src,
                "name": info.get("name"),
                "city": info.get("city"),
                "state": info.get("state"),
                "country": info.get("country"),
                "dst": dst,
                "mode": mode,
                "timeslot": (2 if et & ET_TS2 else 1) if mode == "DMR" else None,
                "private": bool(et & ET_PRIVATE),
                "data": bool(et & ET_DATA),
                "direction": "RF" if et & ET_FROM_MODEM else "Network",
                "talker_alias": None,
                "rssi": None,
                "started": dt_util.utcnow().isoformat(timespec="seconds"),
            }
            return

        # Anruf-Ende
        call = self.active_call if (self.active_call and self.active_call["id"] == msg.get("id")) else None
        if call is None:
            info = self._lookup(src)
            call = {
                "id": msg.get("id"), "src": src, "callsign": info.get("callsign") or src,
                "name": info.get("name"), "country": info.get("country"), "dst": dst,
                "mode": mode, "direction": "RF" if et & ET_FROM_MODEM else "Network",
                "timeslot": (2 if et & ET_TS2 else 1) if mode == "DMR" else None,
                "talker_alias": None,
            }
        ber = msg.get("ber", -1)
        loss = msg.get("loss", -1)
        rssi = msg.get("rssi", 0)
        try:
            when = dt_util.utc_from_timestamp(float(msg.get("ts") or msg.get("started_ts")))
        except (TypeError, ValueError):
            when = dt_util.utcnow()
        if when > dt_util.utcnow():
            when = dt_util.utcnow()
        key = (msg.get("id"), int(when.timestamp()))
        if key in self._seen_calls:
            return False
        self._seen_calls.append(key)
        live = (dt_util.utcnow() - when).total_seconds() < LIVE_MAX_AGE
        ended = {
            "callsign": call.get("callsign"),
            "name": call.get("name"),
            "country": call.get("country"),
            "src": call.get("src"),
            "dst": call.get("dst") or dst,
            "mode": call.get("mode"),
            "timeslot": call.get("timeslot"),
            "direction": call.get("direction"),
            "talker_alias": call.get("talker_alias"),
            "duration": round(float(msg.get("duration", 0)), 1),
            "ber": ber if ber is not None and ber >= 0 else None,
            "loss": loss if loss is not None and loss >= 0 else None,
            "rssi": rssi if rssi else None,
            "timeout": bool(et & ET_TIMEOUT),
            "time": dt_util.as_local(when).isoformat(timespec="seconds"),
        }
        if call is self.active_call:
            self.active_call = None
        # Historie chronologisch halten (Wiedergabe kommt evtl. ungeordnet)
        items = sorted([*self.history, ended], key=lambda c: c["time"], reverse=True)
        self.history = deque(items[:HISTORY_SIZE], maxlen=HISTORY_SIZE)
        self.last_call = self.history[0]
        if live:
            for cb in list(self.call_end_listeners):
                cb(ended)
        return True
