#!/usr/bin/env python3
"""Fetch the owner's Fitbit mobile-data keys from Fitbit's device API.

The account token is entered invisibly and kept in memory. This script sends it
only to android-cdn-api.fitbit.com over HTTPS. It saves keys in a mode-0600 file
outside the project and prints no token or key material.
"""

import base64
import binascii
import getpass
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HOST = "android-cdn-api.fitbit.com"
BASE = f"https://{HOST}/1/user/-/devices"


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        raise RuntimeError("Fitbit API redirected the request. Stopped without forwarding the token.")


def api_get(path: str, token: str) -> object:
    url = BASE + path
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != HOST:
        raise ValueError("Request destination is outside the expected Fitbit API host")
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        RefuseRedirect(),
    )
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    try:
        with opener.open(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f"Fitbit API returned HTTP {response.status}")
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Fitbit API returned HTTP {error.code}") from None


def find_devices(root: object) -> list[dict]:
    if isinstance(root, list):
        items = root
    elif isinstance(root, dict):
        data = root.get("data", root)
        items = data if isinstance(data, list) else data.get("devices", [])
    else:
        items = []
    result = []
    for item in items:
        if not isinstance(item, dict):
            continue
        identifier = next(
            (str(item[key]) for key in ("encodedId", "encoded_id", "id", "deviceId")
             if isinstance(item.get(key), (str, int)) and str(item[key]).isdigit()),
            None,
        )
        if identifier is None:
            identifier = next((value for value in item.values()
                               if isinstance(value, str) and value.isdigit()), None)
        if identifier is None:
            continue
        label = str(item.get("deviceVersion") or item.get("name") or "Fitbit device")
        result.append({"encoded_id": identifier, "label": label})
    return list({item["encoded_id"]: item for item in result}.values())


def parse_keys(root: object) -> list[dict]:
    if not isinstance(root, dict):
        return []
    attrs = root.get("data", {}).get("attributes", {})
    if not isinstance(attrs, dict):
        return []
    result = []
    for role in ("primaryKey", "secondaryKey"):
        entry = attrs.get(role)
        if not isinstance(entry, dict):
            continue
        try:
            key_id = int(entry["keyId"])
            key = base64.b64decode(entry["key"], validate=True)
        except (KeyError, ValueError, TypeError, binascii.Error):
            continue
        if not 0 <= key_id <= 0xFFFFFFFF or len(key) != 16:
            continue
        result.append({
            "role": role,
            "identity": f"MD-{key_id:08X}-00000000",
            "key_hex": key.hex(),
            "expiration": entry.get("expiration"),
        })
    return result


def save_private(data: dict) -> Path:
    directory = Path.home() / ".config" / "airlab"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    path = directory / f"md_keys_{timestamp}.json"
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
        file.write("\n")
    return path


def main() -> int:
    print("Open www.fitbit.com/login in a desktop browser with the account paired to your Air.")
    print("Copy only the oauth_access_token cookie value. Do not paste it into chat.")
    token = getpass.getpass("oauth_access_token value (hidden): ").strip()
    if not token or not re.fullmatch(r"[A-Za-z0-9_\-.]+", token):
        raise ValueError("Expected the value of one oauth_access_token cookie")
    devices = find_devices(api_get(".json", token))
    if not devices:
        raise RuntimeError("No paired devices found in this Fitbit account")
    print(f"Found {len(devices)} device(s).")
    for index, device in enumerate(devices, 1):
        print(f"  {index}. {device['label']}")
    if len(devices) == 1:
        selected = devices[0]
    else:
        choice = int(input("Air device number: "))
        selected = devices[choice - 1]
    encoded_id = urllib.parse.quote(selected["encoded_id"], safe="")
    keys = parse_keys(api_get(f"/device/{encoded_id}/keys.json", token))
    if not keys:
        raise RuntimeError("No 16-byte mobile-data keys returned for that device")
    path = save_private({"device": selected, "keys": keys, "source": HOST})
    print(f"Saved {len(keys)} key(s) to {path}")
    print("Keep that file private. It grants a client access to the band.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, urllib.error.URLError, IndexError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        sys.exit(1)
