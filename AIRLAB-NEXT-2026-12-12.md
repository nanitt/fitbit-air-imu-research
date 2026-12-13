# AirLab next step after the December update announcement

**Updated after the account redirect check.** The Fitbit web-session key route is paused for this Google Health account. Both `fitbit.com` and the direct login route redirect to Google pages. We have not established an `oauth_access_token` cookie for this account. Do not spend more time hunting for one. The current independent step is [collecting the Google Health Android app package with a Windows emulator](WINDOWS-EMULATOR-APK.md) for firmware-path analysis.

As of December 12, 2026, your Air reports `20001.253.2` in Google Health. You see no update card. [Google announced an Air software update on December 10](https://blog.google/products-and-platforms/devices/fitbit/fitbit-air-december-updates), and [9to5Google says to look for an “Update available” card](https://9to5google.com/2026/12/10/fitbit-air-december-2026-update-workouts-pickleball). A report suggests version `254.14`, but Google’s announcement does not confirm that number. Rollout is staged, so your account may receive the update later.

## What Gadgetbridge issue 504 changes

[A November comment in issue 504](https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/504#issuecomment-27927910) describes retrieving the tracker’s mobile-data connection keys from Fitbit’s official device API using a Fitbit web-session token. This works without Android or root according to the commenter. The key permits a normal authenticated Golden Gate session. It does not decrypt historical sync archives or bypass firmware signing.

AirLab previously used only the public `BOOTSTRAP` key. Its native library already contained a custom-key resolver, but the Python transport never configured it. I connected that resolver to an optional private key file. The existing public session remains the default. The full AirLab suite passed with 36 tests. A real authenticated session still needs the owner’s key and has not been tested on the band.

## Account key route status

`~/projects/AirLab/tools/fetch_air_md_keys.py` remains available for a verified Fitbit web-session token. The current Google Health browser flow has not supplied one. The script and authenticated-session transport have passed local tests, but this route is not ready for your account. Do not substitute a Google account token from another domain.

## Test the key in AirLab

Once a private key file exists, `~/projects/AirLab/launch-md.command` starts AirLab using the newest one. Use the established connection order. Discover and connect while the Air is visible through the phone, turn off iPhone Bluetooth, then open Golden Gate promptly. AirLab will reject the attempt if the band uses the public `BOOTSTRAP` identity instead of the configured mobile-data key. If it opens an MD session, read `liveactivity` and `device/state` and compare their status with the earlier `4.01 Unauthorized` results. Start with read-only requests.

This test could reveal more device state. Prior Fitbit research indicates `liveactivity` contains summary metrics such as heart rate and steps. A raw accelerometer or gyroscope stream remains unproven.

## Preserve the coming update

When the **Update available** card appears, do not tap Install until a capture method is ready. The best evidence is the authentic firmware file obtained from the official app or its server response before transfer. A Bluetooth PacketLogger trace alone sees Golden Gate/DTLS ciphertext and cannot establish that the firmware image is readable. Related-device app research identifies a firmware check and file-inbox transfer path, but the exact Air flow remains to be confirmed.

Your preference is to use this Air only. Opening it remains available as a later step if the software routes fail. FCC teardown photos show the case seal was damaged during opening, and the battery covers part of the board. High-resolution board photos would be the first objective of any opening. Debug probing and flashing would follow only after identifying the processor and test points.
