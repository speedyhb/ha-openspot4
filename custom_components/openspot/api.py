"""WebSocket-Client für SharkRF openSPOT4 (lokale API)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
from collections.abc import Callable
from typing import Any
from urllib.parse import unquote

import aiohttp

from .const import WS_PROTOCOL

_LOGGER = logging.getLogger(__name__)

HTTP_TIMEOUT = aiohttp.ClientTimeout(total=8)
REQUEST_TIMEOUT = 6
RECONNECT_DELAY = 10
MAX_RECONNECT_DELAY = 60
HEARTBEAT_TIMEOUT = 60


class OpenSpotError(Exception):
    """Allgemeiner Fehler."""


class OpenSpotAuthError(OpenSpotError):
    """Falsches Passwort."""


def decode(value: Any) -> Any:
    """openSPOT kodiert Texte per URI-Encoding."""
    if isinstance(value, str):
        try:
            return unquote(value)
        except Exception:  # noqa: BLE001
            return value
    return value


class OpenSpotClient:
    """Login per HTTP, danach dauerhafte WebSocket-Verbindung."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        password: str,
        on_message: Callable[[dict[str, Any]], None] | None = None,
        on_connection: Callable[[bool], None] | None = None,
        on_auth_error: Callable[[], None] | None = None,
    ) -> None:
        self._session = session
        self.host = host
        self._password = password
        self._on_message = on_message
        self._on_connection = on_connection
        self._on_auth_error = on_auth_error
        self._jwt: str | None = None
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._pending: dict[int, asyncio.Future] = {}
        self._task: asyncio.Task | None = None
        self._stop = False
        self.connected = False

    @property
    def base(self) -> str:
        return f"http://{self.host}"

    async def _http(self, method: str, path: str, body: Any = None) -> dict[str, Any]:
        """HTTP mit Wiederholung – der openSPOT trennt gelegentlich Verbindungen."""
        last: Exception | None = None
        for attempt in range(5):
            try:
                kwargs: dict[str, Any] = {"timeout": HTTP_TIMEOUT}
                headers = {"Content-Type": "application/json"}
                if self._jwt:
                    headers["Authorization"] = f"Bearer {self._jwt}"
                if body is not None:
                    kwargs["data"] = json.dumps(body)
                async with self._session.request(
                    method, f"{self.base}/{path}", headers=headers, **kwargs
                ) as resp:
                    if resp.status == 401:
                        raise OpenSpotAuthError("Wrong password")
                    resp.raise_for_status()
                    return await resp.json(content_type=None)
            except OpenSpotAuthError:
                raise
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
                last = err
                await asyncio.sleep(0.5 + attempt * 0.5)
        raise OpenSpotError(f"{path}: {last}")

    async def check(self) -> dict[str, Any]:
        """Geräteinfo ohne Login."""
        return await self._http("GET", "check")

    async def login(self) -> str:
        tok = (await self._http("GET", "gettok"))["token"]
        digest = hashlib.sha256((tok + self._password).encode()).hexdigest()
        self._jwt = None
        res = await self._http("POST", "login", {"token": tok, "digest": digest})
        self._jwt = res["jwt"]
        return self._jwt

    # ---------- Laufzeit ----------

    def start(self) -> None:
        self._stop = False
        self._task = asyncio.get_running_loop().create_task(self._run())

    async def stop(self) -> None:
        self._stop = True
        if self._ws is not None and not self._ws.closed:
            await self._ws.close()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass

    def _set_connected(self, value: bool) -> None:
        if self.connected != value:
            self.connected = value
            if self._on_connection:
                self._on_connection(value)

    async def _run(self) -> None:
        failures = 0
        while not self._stop:
            try:
                if not self._jwt:
                    await self.login()
                await self._listen()
                failures = 0
            except OpenSpotAuthError:
                _LOGGER.error(
                    "openSPOT %s: login failed (password changed?) - starting reauth",
                    self.host,
                )
                self._stop = True
                if self._on_auth_error:
                    self._on_auth_error()
            except asyncio.CancelledError:
                raise
            except aiohttp.WSServerHandshakeError as err:
                _LOGGER.debug("WS handshake rejected (%s) - re-authenticating", err.status)
                self._jwt = None
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("openSPOT %s connection lost: %s", self.host, err)
            self._set_connected(False)
            for fut in self._pending.values():
                if not fut.done():
                    fut.set_exception(OpenSpotError("Connection lost"))
            self._pending.clear()
            if not self._stop:
                failures += 1
                await asyncio.sleep(min(RECONNECT_DELAY * failures, MAX_RECONNECT_DELAY))

    async def _listen(self) -> None:
        url = f"ws://{self.host}/{self._jwt}"
        async with self._session.ws_connect(
            url, protocols=(WS_PROTOCOL,), heartbeat=None, autoping=True,
            timeout=aiohttp.ClientWSTimeout(ws_receive=HEARTBEAT_TIMEOUT),
        ) as ws:
            self._ws = ws
            self._set_connected(True)
            _LOGGER.info("Connected to openSPOT %s", self.host)
            async for msg in ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except ValueError:
                        continue
                    self._dispatch(data)
                elif msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.ERROR):
                    break
            if ws.close_code == 4000:
                _LOGGER.warning("openSPOT: session in use elsewhere - re-authenticating")
                self._jwt = None
        self._ws = None

    def _dispatch(self, data: dict[str, Any]) -> None:
        if data.get("type") == "resp":
            fut = self._pending.pop(data.get("id"), None)
            if fut and not fut.done():
                if data.get("code") == 200:
                    resp = data.get("resp")
                    if isinstance(resp, str):
                        try:
                            resp = json.loads(resp)
                        except ValueError:
                            pass
                    fut.set_result(resp)
                else:
                    fut.set_exception(OpenSpotError(f"{data.get('cgi')}: Code {data.get('code')}"))
            return
        if self._on_message:
            try:
                self._on_message(data)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Error processing openSPOT message %s", data.get("type"))

    async def request(self, rtype: str, cgi: str, data: dict | None = None) -> Any:
        if self._ws is None or self._ws.closed:
            raise OpenSpotError("Not connected")
        rid = random.randint(1, 65534)
        while rid in self._pending:
            rid = random.randint(1, 65534)
        msg: dict[str, Any] = {"type": rtype, "cgi": cgi, "id": rid}
        if data is not None:
            msg["data"] = json.dumps(data)
        fut = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        try:
            await self._ws.send_str(json.dumps(msg))
            return await asyncio.wait_for(fut, REQUEST_TIMEOUT)
        finally:
            self._pending.pop(rid, None)

    async def get(self, cgi: str) -> Any:
        return await self.request("get", cgi)

    async def post(self, cgi: str, data: dict) -> Any:
        return await self.request("post", cgi, data)
