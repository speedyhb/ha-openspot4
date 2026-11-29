"""Konstanten für die openSPOT-Integration."""

DOMAIN = "openspot"
WS_PROTOCOL = "openspot4"
SIGNAL_UPDATE = f"{DOMAIN}_update_{{}}"
HISTORY_SIZE = 20

# Gerätezustand (Push "state")
STATE_NAMES: dict[int, str] = {
    1: "Hardwarefehler",
    2: "Sendet (Modem TX)",
    3: "Sendet CW-ID",
    4: "BCLO aktiv",
    5: "Empfängt (Modem RX)",
    6: "Empfang ignoriert",
    7: "WLAN getrennt",
    8: "WLAN startet",
    9: "AP-Modus, kein Client",
    10: "AP-Modus, Client verbunden",
    11: "WLAN verbindet",
    12: "Internetfehler",
    13: "Spezial-Connector aktiv",
    14: "Connector verbindet",
    15: "Verbunden",
    16: "Startet neu",
    17: "Schaltet ab",
    18: "Anruf aus dem Netz",
    19: "Anruf vom Gerät",
}
CONNECTED_STATES = {2, 3, 4, 5, 6, 15, 18, 19}

CONNECTOR_NAMES: dict[int, str] = {
    0: "Null",
    1: "DMRplus",
    2: "Homebrew/MMDVM",
    3: "DCS/XLX",
    4: "FCS",
    5: "SharkRF IP Connector Client",
    6: "SharkRF IP Connector Server",
    7: "AutoCal",
    8: "REF/XRF",
    9: "YSFReflector",
    10: "DAPNET",
    11: "NXDNReflector",
    12: "APRS",
    13: "P25Reflector",
}

MODEM_MODES: dict[int, str] = {
    0: "Idle",
    1: "DMR",
    2: "D-STAR",
    3: "C4FM",
    4: "C4FM Half",
    5: "NXDN",
    6: "P25",
    7: "POCSAG",
}

# Bits im Feld "entrytype" von calllog
ET_DATA = 1
ET_FROM_MODEM = 2
ET_PRIVATE = 4
ET_START = 8
ET_TIMEOUT = 32
ET_TS2 = 64
ET_MODES = {
    2048: "DMR",
    4096: "C4FM",
    8192: "D-STAR",
    16384: "NXDN",
    32768: "P25",
    65536: "POCSAG",
}
