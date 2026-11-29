"""Constants for the openSPOT integration."""

DOMAIN = "openspot"
WS_PROTOCOL = "openspot4"
SIGNAL_UPDATE = f"{DOMAIN}_update_{{}}"
HISTORY_SIZE = 20

# Device state (push "state")
STATE_NAMES: dict[int, str] = {
    1: "Hardware fault",
    2: "Transmitting (modem TX)",
    3: "Transmitting CW ID",
    4: "BCLO active",
    5: "Receiving (modem RX)",
    6: "Reception ignored",
    7: "Wi-Fi disconnected",
    8: "Wi-Fi starting",
    9: "AP mode, no client",
    10: "AP mode, client connected",
    11: "Wi-Fi connecting",
    12: "Internet error",
    13: "Special connector active",
    14: "Connector connecting",
    15: "Connected",
    16: "Rebooting",
    17: "Shutting down",
    18: "Call from network",
    19: "Call from device",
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

# Bits in the calllog "entrytype" field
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

# Firmware-Upgrade-Prozess (Push "fwustate")
FWU_STATE_NAMES: dict[int, str] = {
    0: "External flash not found",
    1: "Idle",
    2: "Checking for updates",
    3: "Retrying check",
    4: "Up to date",
    5: "Firmware update available",
    6: "Data update available",
    7: "Firmware and data update available",
    8: "Preparing download",
    9: "Downloading",
    10: "Reboot to bootloader scheduled",
    11: "Reboot scheduled (RX/TX delay)",
    12: "Downloading auth token",
    13: "Verifying stored data",
    14: "Erasing external flash",
}
